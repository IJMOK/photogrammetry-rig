#include "motion.h"

#include <FastAccelStepper.h>
#include <TMCStepper.h>

#include "config.h"
#include "rigcore.h"
#include "settings.h"

namespace motion {
namespace {

FastAccelStepperEngine engine;
FastAccelStepper* st[2] = {nullptr, nullptr};
TMC2209Stepper* drv[2] = {nullptr, nullptr};
DriverHealth health[2];
const char* kAxisName[2] = {"yaw", "pitch"};

rig::AxisCfg axisCfg[2];  // the config the step counts were made with

bool g_homed = false;
bool g_estop = false;
String g_estopReason;
String g_lastError;
bool g_holdYaw = false;
uint32_t g_yawIdleSince = 0;
uint32_t g_lastPoll = 0;
uint8_t g_pollIdx = 0;
bool g_reconfig[2] = {true, true};

// debounced inputs
bool g_home = false, g_estopBtn = false;
uint8_t g_homeCnt = 0, g_estopCnt = 0;

enum class HP : uint8_t { None, Clear, Fast, Settle1, Backoff, Slow, Settle2, Park };
HP g_hp = HP::None;
uint32_t g_homeStart = 0;
const char* kHpName[] = {"", "clearing switch", "seeking", "touched", "backing off",
                         "re-approaching", "found", "parking"};

rig::AxisCfg makeAxis(Axis a) {
  rig::AxisCfg c;
  c.ratio = a == YAW ? cfg.yawRatio : cfg.pitchRatio;
  c.fullSteps = MOTOR_FULL_STEPS;
  c.microsteps = cfg.microsteps;
  return c;
}

rig::Limits limits() {
  rig::Limits l;
  l.pitchMin = cfg.pitchMin;
  l.pitchMax = cfg.pitchMax;
  return l;
}

double spd(Axis a) { return rig::stepsPerDeg(axisCfg[a]); }
long toSteps(Axis a, double deg) { return rig::degToSteps(deg, axisCfg[a]); }
double toDeg(Axis a, long steps) { return rig::stepsToDeg(steps, axisCfg[a]); }

// approach direction for homing: towards whichever soft limit the switch is nearer
int homeDir() { return cfg.pitchHomeDeg >= (cfg.pitchMin + cfg.pitchMax) / 2 ? 1 : -1; }

void setSpeed(Axis a, float degPerS, float degPerS2) {
  uint32_t hz = (uint32_t)max(1.0, degPerS * spd(a));
  int32_t acc = (int32_t)max(1.0, degPerS2 * spd(a));
  st[a]->setSpeedInHz(hz);
  st[a]->setAcceleration(acc);
}

void applyDirections() {
  st[YAW]->setDirectionPin(pins::YAW_DIR, !cfg.yawInvert);
  st[PITCH]->setDirectionPin(pins::PITCH_DIR, !cfg.pitchInvert);
}

void configureDriver(Axis a) {
  TMC2209Stepper& d = *drv[a];
  const bool yaw = a == YAW;
  d.begin();  // pdn_disable + mstep_reg_select
  d.I_scale_analog(false);
  d.internal_Rsense(false);
  d.toff(4);
  d.blank_time(24);
  d.microsteps(cfg.microsteps);
  d.intpol(true);
  d.en_spreadCycle(false);  // StealthChop
  d.pwm_autoscale(true);
  d.pwm_autograd(true);
  d.TPWMTHRS(0);  // StealthChop at all speeds
  d.multistep_filt(true);
  float hold = (yaw ? cfg.yawHoldPct : cfg.pitchHoldPct) / 100.0f;
  d.rms_current((uint16_t)(yaw ? cfg.yawCurrentMa : cfg.pitchCurrentMa), hold);
  d.iholddelay(6);
  d.TPOWERDOWN(20);  // ~0.4 s to drop to hold current
}

// Poll one driver: comm check, (re)configure if needed, read status.
void pollDriver(Axis a) {
  DriverHealth& h = health[a];
  TMC2209Stepper& d = *drv[a];
  uint32_t ioin = d.IOIN();
  h.version = ioin >> 24;
  bool comm = h.version == 0x21;
  if (!comm) {
    if (h.comm) g_lastError = String(kAxisName[a]) + " driver UART lost (12 V off?)";
    h.comm = false;
    h.configured = false;
    return;
  }
  h.comm = true;
  h.gconf = d.GCONF();
  bool ok = (h.gconf & 0xC0) == 0xC0;  // pdn_disable + mstep_reg_select
  if (!ok && h.configured) {
    h.resets++;
    g_lastError = String(kAxisName[a]) + " driver reset (power blip?)";
    if (a == PITCH && g_homed) {
      g_homed = false;  // it lost hold, so the position can't be trusted
      g_lastError += ": pitch needs homing";
    }
  }
  if (!ok || g_reconfig[a]) {
    configureDriver(a);
    g_reconfig[a] = false;
    h.gconf = d.GCONF();
    ok = (h.gconf & 0xC0) == 0xC0;
  }
  h.configured = ok;
  h.ifcnt = d.IFCNT();
  uint32_t s = d.DRV_STATUS();
  h.drvStatus = s;
  h.otpw = s & (1u << 0);
  h.ot = s & (1u << 1);
  h.s2g = s & ((1u << 2) | (1u << 3) | (1u << 4) | (1u << 5));  // s2ga/b, s2vsa/b
  h.ol = s & ((1u << 6) | (1u << 7));
  h.csActual = (s >> 16) & 0x1F;
  h.stst = s & (1u << 31);
  if (h.ot) estop(String(kAxisName[a]) + " driver over-temperature");
  else if (h.s2g) estop(String(kAxisName[a]) + " driver short circuit");
}

bool readHomeRaw() {
  bool high = digitalRead(pins::HOME) == HIGH;
  return cfg.homeHighTriggered ? high : !high;
}

void debounce(bool raw, bool& state, uint8_t& cnt) {
  if (raw == state) {
    cnt = 0;
  } else if (++cnt >= 3) {
    state = raw;
    cnt = 0;
  }
}

bool checkReady(Axis a, String& msg) {
  if (g_estop) {
    msg = "E-stop active: clear it first";
    return false;
  }
  if (!health[a].configured) {
    msg = String(kAxisName[a]) + " driver not configured over UART (12 V on? wiring?)";
    return false;
  }
  return true;
}

void homingFail(const String& why) {
  st[PITCH]->stopMove();
  g_hp = HP::None;
  g_homed = false;
  g_lastError = "homing failed: " + why;
  Serial.println(g_lastError);
}

void homingLoop() {
  if (g_hp == HP::None) return;
  FastAccelStepper* p = st[PITCH];
  const int dir = homeDir();
  const long homeSteps = toSteps(PITCH, cfg.pitchHomeDeg);
  if (millis() - g_homeStart > (uint32_t)(cfg.homeTimeoutS * 1000)) {
    homingFail("timeout");
    return;
  }
  switch (g_hp) {
    case HP::Clear:  // switch was pressed at the start: move away first
      if (!g_home) {
        p->stopMove();
        g_hp = HP::Settle1;  // treat as "touched", then back off normally
      } else if (!p->isRunning()) {
        homingFail("switch still triggered after moving away (wire broken? NC switch?)");
      }
      break;
    case HP::Fast:
      if (g_home) {
        p->forceStopAndNewPosition(homeSteps);
        g_hp = HP::Settle1;
      } else if (!p->isRunning()) {
        homingFail("switch not found within " + String(cfg.homeTravel, 0) + " deg");
      }
      break;
    case HP::Settle1:
      if (!p->isRunning()) {
        setSpeed(PITCH, cfg.homeFast, cfg.homeFast * 4);
        p->move(-dir * toSteps(PITCH, cfg.homeBackoff));
        g_hp = HP::Backoff;
      }
      break;
    case HP::Backoff:
      if (!p->isRunning()) {
        if (g_home) {
          homingFail("switch did not release after back-off");
          return;
        }
        setSpeed(PITCH, cfg.homeSlow, cfg.homeSlow * 10);
        p->move(dir * toSteps(PITCH, cfg.homeBackoff * 2 + 2));
        g_hp = HP::Slow;
      }
      break;
    case HP::Slow:
      if (g_home) {
        p->forceStopAndNewPosition(homeSteps);
        g_hp = HP::Settle2;
      } else if (!p->isRunning()) {
        homingFail("switch not found on slow re-approach");
      }
      break;
    case HP::Settle2:
      if (!p->isRunning()) {
        p->setCurrentPosition(homeSteps);
        g_homed = true;
        g_lastError = "";
        Serial.printf("homed: pitch = %.1f deg\n", cfg.pitchHomeDeg);
        setSpeed(PITCH, cfg.pitchSpeed, cfg.pitchAccel);
        p->moveTo(toSteps(PITCH, rig::clampPitch(cfg.pitchParkDeg, limits())));
        g_hp = HP::Park;
      }
      break;
    case HP::Park:
      if (!p->isRunning()) g_hp = HP::None;
      break;
    default:
      break;
  }
}

void safetyLoop() {
  debounce(readHomeRaw(), g_home, g_homeCnt);
  debounce(digitalRead(pins::ESTOP) == HIGH, g_estopBtn, g_estopCnt);
  if (cfg.estopButton && g_estopBtn && !g_estop) estop("E-stop button");

  // Switch open far from where it should be: lost steps or a broken wire.
  if (g_homed && g_hp == HP::None && g_home && !g_estop &&
      fabs(pitchDeg() - cfg.pitchHomeDeg) > 3.0f) {
    estop("home switch tripped at pitch " + String(pitchDeg(), 1) + " deg (wiring?)");
  }
}

void idleLoop() {
  // Yaw driver off when idle (unless asked to hold).
  if (st[YAW]->isRunning()) {
    g_yawIdleSince = millis();
  } else if (cfg.yawIdleOff && !g_holdYaw && millis() - g_yawIdleSince > 500) {
    st[YAW]->disableOutputs();
  }
}

}  // namespace

// ------------------------------------------------------------------ API ---

void begin() {
  pinMode(pins::HOME, INPUT_PULLUP);
  pinMode(pins::ESTOP, INPUT_PULLUP);
  pinMode(pins::YAW_EN, OUTPUT);
  pinMode(pins::PITCH_EN, OUTPUT);
  digitalWrite(pins::YAW_EN, HIGH);  // drivers off
  digitalWrite(pins::PITCH_EN, HIGH);

  axisCfg[YAW] = makeAxis(YAW);
  axisCfg[PITCH] = makeAxis(PITCH);

  engine.init();
  st[YAW] = engine.stepperConnectToPin(pins::YAW_STEP);
  st[PITCH] = engine.stepperConnectToPin(pins::PITCH_STEP);
  if (!st[YAW] || !st[PITCH]) {
    g_estop = true;
    g_estopReason = "stepper engine init failed";
    return;
  }
  st[YAW]->setEnablePin(pins::YAW_EN, true);
  st[PITCH]->setEnablePin(pins::PITCH_EN, true);
  st[YAW]->setAutoEnable(false);
  st[PITCH]->setAutoEnable(false);
  st[YAW]->disableOutputs();
  st[PITCH]->disableOutputs();
  applyDirections();
  setSpeed(YAW, cfg.yawSpeed, cfg.yawAccel);
  setSpeed(PITCH, cfg.pitchSpeed, cfg.pitchAccel);

  Serial2.begin(TMC_BAUD, SERIAL_8N1, pins::TMC_RX, pins::TMC_TX);
  drv[YAW] = new TMC2209Stepper(&Serial2, cfg.rSense, TMC_ADDR_YAW);
  drv[PITCH] = new TMC2209Stepper(&Serial2, cfg.rSense, TMC_ADDR_PITCH);
  pollDriver(YAW);
  pollDriver(PITCH);
  g_home = readHomeRaw();
  g_estopBtn = digitalRead(pins::ESTOP) == HIGH;
}

void loop() {
  if (!st[YAW]) return;
  safetyLoop();
  homingLoop();
  idleLoop();
  // Driver poll: one driver per call, skipped during the slow homing touch
  // (a UART read blocks for a few ms).
  if (millis() - g_lastPoll > DRIVER_POLL_MS / 2 && g_hp != HP::Slow && g_hp != HP::Fast) {
    g_lastPoll = millis();
    pollDriver((Axis)g_pollIdx);
    g_pollIdx ^= 1;
  }
}

float yawDeg() { return st[YAW] ? toDeg(YAW, st[YAW]->getCurrentPosition()) : 0; }
float pitchDeg() { return st[PITCH] ? toDeg(PITCH, st[PITCH]->getCurrentPosition()) : 0; }
float yawTargetDeg() { return st[YAW] ? toDeg(YAW, st[YAW]->targetPos()) : 0; }
float pitchTargetDeg() { return st[PITCH] ? toDeg(PITCH, st[PITCH]->targetPos()) : 0; }
bool moving() { return st[YAW] && (st[YAW]->isRunning() || st[PITCH]->isRunning()); }
bool homed() { return g_homed; }
bool homing() { return g_hp != HP::None; }
const char* homingPhase() { return kHpName[(int)g_hp]; }
bool estopped() { return g_estop; }
const String& estopReason() { return g_estopReason; }
const String& lastError() { return g_lastError; }
bool homeSwitch() { return g_home; }
bool estopButtonOpen() { return g_estopBtn; }

bool jog(Axis axis, float deg, String& msg) {
  if (axis == YAW) {
    if (homing()) {
      msg = "busy homing";
      return false;
    }
    if (!checkReady(YAW, msg)) return false;
    setSpeed(YAW, cfg.yawSpeed, cfg.yawAccel);
    st[YAW]->enableOutputs();
    // jog relative to the current target, so repeated taps add up
    long base = st[YAW]->isRunning() ? st[YAW]->targetPos() : st[YAW]->getCurrentPosition();
    st[YAW]->moveTo(base + toSteps(YAW, deg));
    return true;
  }
  float base = st[PITCH]->isRunning() ? pitchTargetDeg() : pitchDeg();
  return gotoAngles(false, 0, true, base + deg, msg);
}

bool gotoAngles(bool hasYaw, float yaw, bool hasPitch, float pitch, String& msg) {
  Speeds s{cfg.yawSpeed, cfg.yawAccel, cfg.pitchSpeed, cfg.pitchAccel};
  if (!hasYaw) yaw = NAN;
  if (!hasPitch) pitch = NAN;
  return moveTo(yaw, pitch, s, msg);
}

bool moveTo(float yaw, float pitch, const Speeds& s, String& msg) {
  const bool doYaw = !isnan(yaw), doPitch = !isnan(pitch);
  if (homing()) {
    msg = "busy homing";
    return false;
  }
  if (doYaw && !checkReady(YAW, msg)) return false;
  if (doPitch) {
    if (!checkReady(PITCH, msg)) return false;
    if (!g_homed) {
      msg = "pitch not homed: run home first";
      return false;
    }
  }
  if (doPitch) {
    float target = rig::clampPitch(pitch, limits());
    if (target != pitch) msg = "pitch clamped to " + String(target, 1);
    setSpeed(PITCH, s.pitchSpeed, s.pitchAccel);
    st[PITCH]->enableOutputs();
    st[PITCH]->moveTo(toSteps(PITCH, target));
  }
  if (doYaw) {
    setSpeed(YAW, s.yawSpeed, s.yawAccel);
    st[YAW]->enableOutputs();
    st[YAW]->moveTo(toSteps(YAW, yaw));
  }
  return true;
}

bool startHoming(String& msg) {
  if (homing()) {
    msg = "already homing";
    return false;
  }
  if (!checkReady(PITCH, msg)) return false;
  if (moving()) {
    msg = "wait for motion to stop";
    return false;
  }
  const int dir = homeDir();
  g_homed = false;
  g_lastError = "";
  g_homeStart = millis();
  st[PITCH]->enableOutputs();
  setSpeed(PITCH, cfg.homeFast, cfg.homeFast * 4);
  if (g_home) {
    // already on the switch (or the wire is broken): move away first
    st[PITCH]->move(-dir * toSteps(PITCH, cfg.homeBackoff * 3));
    g_hp = HP::Clear;
  } else {
    st[PITCH]->move(dir * toSteps(PITCH, cfg.homeTravel));
    g_hp = HP::Fast;
  }
  msg = "homing";
  return true;
}

bool zeroYaw(String& msg) {
  if (st[YAW]->isRunning()) {
    msg = "yaw is moving";
    return false;
  }
  st[YAW]->setCurrentPosition(0);
  msg = "yaw zeroed";
  return true;
}

void stop() {
  if (g_hp != HP::None) {
    g_hp = HP::None;
    g_lastError = "homing cancelled";
  }
  st[YAW]->stopMove();
  st[PITCH]->stopMove();
}

void estop(const String& reason) {
  if (!st[YAW]) return;
  st[YAW]->forceStopAndNewPosition(st[YAW]->getCurrentPosition());
  st[PITCH]->forceStopAndNewPosition(st[PITCH]->getCurrentPosition());
  st[YAW]->disableOutputs();
  st[PITCH]->disableOutputs();
  digitalWrite(pins::YAW_EN, HIGH);
  digitalWrite(pins::PITCH_EN, HIGH);
  g_hp = HP::None;
  g_homed = false;  // pitch may have dropped with the driver off
  if (!g_estop) Serial.println("E-STOP: " + reason);
  g_estop = true;
  g_estopReason = reason;
}

bool clearEstop(String& msg) {
  if (cfg.estopButton && g_estopBtn) {
    msg = "E-stop button is still open";
    return false;
  }
  for (int a = 0; a < 2; ++a)
    if (health[a].ot || health[a].s2g) {
      msg = String(kAxisName[a]) + " driver still reports a fault";
      return false;
    }
  g_estop = false;
  g_estopReason = "";
  msg = "E-stop cleared: home before moving pitch";
  return true;
}

void holdYaw(bool on) {
  g_holdYaw = on;
  if (on && !g_estop) st[YAW]->enableOutputs();
}

void normaliseYaw() {
  if (st[YAW]->isRunning()) return;
  long rev = toSteps(YAW, 360.0);
  long pos = st[YAW]->getCurrentPosition();
  if (rev <= 0 || (pos >= 0 && pos < rev)) return;
  long w = pos % rev;
  if (w < 0) w += rev;
  st[YAW]->setCurrentPosition(w);
}

const DriverHealth& driver(Axis a) { return health[a]; }
bool driverReady(Axis a) { return health[a].configured; }

void driversJson(JsonArray arr) {
  for (int a = 0; a < 2; ++a) {
    const DriverHealth& h = health[a];
    JsonObject o = arr.add<JsonObject>();
    o["axis"] = kAxisName[a];
    o["addr"] = a == YAW ? TMC_ADDR_YAW : TMC_ADDR_PITCH;
    o["comm"] = h.comm;
    o["configured"] = h.configured;
    o["version"] = h.version;
    o["ifcnt"] = h.ifcnt;
    char buf[12];
    snprintf(buf, sizeof buf, "0x%08lX", (unsigned long)h.gconf);
    o["gconf"] = buf;
    snprintf(buf, sizeof buf, "0x%08lX", (unsigned long)h.drvStatus);
    o["drv_status"] = buf;
    o["ot"] = h.ot;
    o["otpw"] = h.otpw;
    o["s2g"] = h.s2g;
    o["ol"] = h.ol;
    o["stst"] = h.stst;
    o["cs"] = h.csActual;
    o["resets"] = h.resets;
    o["enabled"] = digitalRead(a == YAW ? pins::YAW_EN : pins::PITCH_EN) == LOW;
  }
}

void settingsChanged(const String& key) {
  // Keep yaw in degrees across a gearing change; pitch must re-home.
  rig::AxisCfg newYaw = makeAxis(YAW), newPitch = makeAxis(PITCH);
  bool gearing = newYaw.ratio != axisCfg[YAW].ratio || newYaw.microsteps != axisCfg[YAW].microsteps ||
                 newPitch.ratio != axisCfg[PITCH].ratio ||
                 newPitch.microsteps != axisCfg[PITCH].microsteps;
  bool dirs = key == "*" || key == "yaw_invert" || key == "pitch_invert";
  if (gearing && !st[YAW]->isRunning()) {
    double y = yawDeg();
    axisCfg[YAW] = newYaw;
    st[YAW]->setCurrentPosition(toSteps(YAW, y));
  }
  if (gearing || key == "pitch_invert" || key == "*") {
    axisCfg[PITCH] = newPitch;
    if (g_homed) {
      g_homed = false;
      g_lastError = "pitch gearing/direction changed: home again";
    }
  }
  if (dirs) applyDirections();
  if (key == "*" || key.endsWith("_ma") || key.endsWith("_pct") || key == "microsteps") {
    g_reconfig[YAW] = g_reconfig[PITCH] = true;  // applied at the next poll
  }
}

}  // namespace motion
