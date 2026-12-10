// Host unit tests for rigcore: python -m platformio test -e native
#include <unity.h>

#include <math.h>

#include "rigcore.h"

using namespace rig;

static AxisCfg yawAxis() { return AxisCfg{4.0f, 200, 16}; }
static AxisCfg pitchAxis() { return AxisCfg{5.0f, 200, 16}; }

void setUp() {}
void tearDown() {}

// ---- conversions ----

static void test_steps_per_deg() {
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 4.0 * 3200 / 360.0, stepsPerDeg(yawAxis()));
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 5.0 * 3200 / 360.0, stepsPerDeg(pitchAxis()));
  // one output turn
  TEST_ASSERT_EQUAL(12800, degToSteps(360, yawAxis()));
  TEST_ASSERT_EQUAL(16000, degToSteps(360, pitchAxis()));
  TEST_ASSERT_EQUAL(-4000, degToSteps(-90, pitchAxis()));
}

static void test_round_trip() {
  const AxisCfg axes[] = {yawAxis(), pitchAxis(), AxisCfg{1.0f, 200, 8}};
  for (const AxisCfg& a : axes) {
    const double resolution = 1.0 / stepsPerDeg(a);
    for (double d = -720; d <= 720; d += 0.37) {
      double back = stepsToDeg(degToSteps(d, a), a);
      TEST_ASSERT_DOUBLE_WITHIN(resolution / 2 + 1e-9, d, back);
    }
    for (long s = -50000; s <= 50000; s += 777) TEST_ASSERT_EQUAL(s, degToSteps(stepsToDeg(s, a), a));
  }
}

static void test_clamp() {
  Limits l;  // -45..90
  TEST_ASSERT_EQUAL_FLOAT(-45, clampPitch(-100, l));
  TEST_ASSERT_EQUAL_FLOAT(90, clampPitch(120, l));
  TEST_ASSERT_EQUAL_FLOAT(12.5f, clampPitch(12.5f, l));
  TEST_ASSERT_EQUAL_FLOAT(-45, clampPitch(-45, l));
  TEST_ASSERT_EQUAL_FLOAT(90, clampPitch(90, l));
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 350, wrap360(-10));
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 10, wrap360(730));
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 0, wrap360(360));
}

// ---- planner ----

static void test_default_stop_count() {
  Profile p;  // standard: 4 rings, 10 deg
  auto stops = planStops(p);
  TEST_ASSERT_EQUAL(4 * 36, (int)stops.size());
  TEST_ASSERT_EQUAL(144, totalShots(p));
  p.shotsPerStop = 3;
  TEST_ASSERT_EQUAL(432, totalShots(p));

  auto b = builtinProfiles();
  TEST_ASSERT_EQUAL(3, (int)b.size());
  TEST_ASSERT_EQUAL(2 * 18, (int)planStops(b[0]).size());  // quick
  TEST_ASSERT_EQUAL(6 * 48, (int)planStops(b[2]).size());  // detailed
}

static void test_serpentine_order() {
  Profile p;
  auto s = planStops(p);
  // ring 0 forwards 0..350
  TEST_ASSERT_EQUAL_FLOAT(-30, s[0].pitch);
  TEST_ASSERT_EQUAL_FLOAT(0, s[0].yaw);
  TEST_ASSERT_EQUAL_FLOAT(350, s[35].yaw);
  // ring 1 backwards from 350 to 0: no yaw move at the ring change
  TEST_ASSERT_EQUAL(1, s[36].ring);
  TEST_ASSERT_EQUAL_FLOAT(0, s[36].pitch);
  TEST_ASSERT_EQUAL_FLOAT(350, s[36].yaw);
  TEST_ASSERT_EQUAL_FLOAT(340, s[37].yaw);
  TEST_ASSERT_EQUAL_FLOAT(0, s[71].yaw);
  // ring 2 forwards again
  TEST_ASSERT_EQUAL_FLOAT(0, s[72].yaw);
  TEST_ASSERT_EQUAL_FLOAT(10, s[73].yaw);
  // every ring covers each yaw angle exactly once
  for (int r = 0; r < 4; ++r) {
    bool seen[36] = {false};
    for (const Stop& st : s)
      if (st.ring == r) {
        int k = (int)lround(wrap360(st.yaw) / 10.0) % 36;
        TEST_ASSERT_FALSE(seen[k]);
        seen[k] = true;
      }
  }
  // consecutive stops never move yaw more than one step
  for (size_t i = 1; i < s.size(); ++i) TEST_ASSERT_TRUE(fabs(s[i].yaw - s[i - 1].yaw) <= 10.001);
}

static void test_non_serpentine_order() {
  Profile p;
  p.serpentine = false;
  auto s = planStops(p, 5.0f);
  TEST_ASSERT_EQUAL_FLOAT(5, s[0].yaw);
  TEST_ASSERT_EQUAL_FLOAT(355, s[35].yaw);
  TEST_ASSERT_EQUAL_FLOAT(365, s[36].yaw);  // carries on forwards
  for (size_t i = 1; i < s.size(); ++i) TEST_ASSERT_TRUE(s[i].yaw > s[i - 1].yaw);
}

static void test_uneven_step() {
  Profile p;
  p.yawStepDeg = 7.0f;  // 360/7 = 51.4 -> 51 stops spread evenly
  TEST_ASSERT_EQUAL(51, stopsPerRing(7.0f));
  auto s = planStops(p);
  TEST_ASSERT_EQUAL(4 * 51, (int)s.size());
  TEST_ASSERT_FLOAT_WITHIN(1e-3, 360.0f / 51, s[1].yaw - s[0].yaw);
}

// ---- ETA ----

static void test_move_time() {
  // triangular: 2*sqrt(d/a)
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 2.0, moveTimeS(1, 100, 1));
  // trapezoid: d/v + v/a
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, 100.0 / 10 + 10.0 / 20, moveTimeS(100, 10, 20));
  TEST_ASSERT_DOUBLE_WITHIN(1e-9, moveTimeS(30, 10, 5), moveTimeS(-30, 10, 5));
  TEST_ASSERT_EQUAL_DOUBLE(0, moveTimeS(0, 10, 5));
  // monotonic in distance
  double prev = 0;
  for (double d = 0.1; d < 400; d += 0.5) {
    double t = moveTimeS(d, 30, 60);
    TEST_ASSERT_TRUE(t >= prev);
    prev = t;
  }
}

static void test_eta() {
  Profile p;
  auto s = planStops(p);
  double full = estimateSeconds(p, s, 0, 0, 0);
  // plausible: at least the waiting time, and not wildly more
  double waits = s.size() * (p.settleMs + kShutterPressMs + p.postShotMs) / 1000.0;
  TEST_ASSERT_TRUE(full > waits);
  TEST_ASSERT_TRUE(full < waits * 1.5);
  // standard profile lands somewhere 5-10 minutes
  TEST_ASSERT_TRUE(full > 300 && full < 600);  // 1 s settle since 10 Dec
  // remaining time falls as the scan goes on
  double prev = full + 1;
  for (size_t i = 0; i <= s.size(); ++i) {
    double t = estimateSeconds(p, s, i, i ? s[i - 1].pitch : 0, i ? s[i - 1].yaw : 0);
    TEST_ASSERT_TRUE(t < prev);
    prev = t;
  }
  TEST_ASSERT_EQUAL_DOUBLE(0, estimateSeconds(p, s, s.size(), 0, 0));
  // more shots or longer waits take longer
  Profile q = p;
  q.shotsPerStop = 2;
  TEST_ASSERT_TRUE(estimateSeconds(q, planStops(q), 0, 0, 0) > full);
  q = p;
  q.yawSpeed = 5;
  TEST_ASSERT_TRUE(estimateSeconds(q, planStops(q), 0, 0, 0) > full);
}

// ---- validation / JSON ----

static void test_builtins_valid() {
  Limits l;
  std::string err;
  for (const Profile& p : builtinProfiles()) TEST_ASSERT_TRUE_MESSAGE(validateProfile(p, l, err), err.c_str());
}

static void test_invalid_profiles() {
  Limits l;
  std::string err;
  Profile p;
  p.rings = {};
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.rings = {-60};  // below -45
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.rings = {95};
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.yawStepDeg = 0;
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.yawStepDeg = NAN;
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.shotsPerStop = 0;
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.name = "";
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.name = "bad\"name";
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.yawSpeed = -1;
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p = Profile();
  p.rings.assign(13, 0.0f);
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
}

static bool parse(const char* json, Profile& p, std::string& err) {
  JsonDocument doc;
  if (deserializeJson(doc, json)) {
    err = "bad json";
    return false;
  }
  return profileFromJson(doc.as<JsonVariantConst>(), p, err);
}

static void test_json_round_trip() {
  Profile a = builtinProfiles()[2];
  a.settleMs = 750;
  a.serpentine = false;
  a.shotsPerStop = 2;
  JsonDocument doc;
  profileToJson(a, doc.to<JsonObject>());
  std::string text;
  serializeJson(doc, text);
  Profile b;
  std::string err;
  TEST_ASSERT_TRUE_MESSAGE(parse(text.c_str(), b, err), err.c_str());
  TEST_ASSERT_EQUAL_STRING(a.name.c_str(), b.name.c_str());
  TEST_ASSERT_EQUAL(a.rings.size(), b.rings.size());
  for (size_t i = 0; i < a.rings.size(); ++i) TEST_ASSERT_EQUAL_FLOAT(a.rings[i], b.rings[i]);
  TEST_ASSERT_EQUAL_FLOAT(a.yawStepDeg, b.yawStepDeg);
  TEST_ASSERT_EQUAL(a.settleMs, b.settleMs);
  TEST_ASSERT_EQUAL(a.shotsPerStop, b.shotsPerStop);
  TEST_ASSERT_FALSE(b.serpentine);
}

static void test_json_rejects() {
  Profile p;
  std::string err;
  TEST_ASSERT_FALSE(parse("[1,2]", p, err));
  TEST_ASSERT_FALSE(parse("{\"rings\":[0]}", p, err));  // no name
  TEST_ASSERT_FALSE(parse("{\"name\":\"x\",\"rings\":\"0,30\"}", p, err));
  TEST_ASSERT_FALSE(parse("{\"name\":\"x\",\"rings\":[0,\"a\"]}", p, err));
  TEST_ASSERT_FALSE(parse("{\"name\":\"x\",\"yaw_step\":\"ten\"}", p, err));
  TEST_ASSERT_FALSE(parse("{\"name\":\"x\",\"settle_ms\":-5}", p, err));
  TEST_ASSERT_FALSE(parse("{\"name\":\"x\",\"serpentine\":3}", p, err));
  // parses but fails validation
  Limits l;
  TEST_ASSERT_TRUE(parse("{\"name\":\"x\",\"rings\":[100]}", p, err));
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  // minimal profile gets defaults
  TEST_ASSERT_TRUE(parse("{\"name\":\"mini\"}", p, err));
  TEST_ASSERT_EQUAL(4, (int)p.rings.size());
  TEST_ASSERT_TRUE(validateProfile(p, l, err));
}

void test_ring_steps() {
  Profile p;
  p.rings = {-30.0f, 0.0f, 60.0f};
  p.yawStepDeg = 12.0f;
  p.ringSteps = {15.0f, 0.0f, 24.0f};  // 0 = use yaw_step
  TEST_ASSERT_EQUAL(24, stopsInRing(p, 0));
  TEST_ASSERT_EQUAL(30, stopsInRing(p, 1));
  TEST_ASSERT_EQUAL(15, stopsInRing(p, 2));
  TEST_ASSERT_EQUAL(69, totalShots(p));
  auto s = planStops(p);
  TEST_ASSERT_EQUAL(69, (int)s.size());
  // serpentine: ring 1 starts where ring 0 ended and steps back by 12
  TEST_ASSERT_FLOAT_WITHIN(1e-3, 345.0f, s[23].yaw);
  TEST_ASSERT_FLOAT_WITHIN(1e-3, 345.0f, s[24].yaw);
  TEST_ASSERT_FLOAT_WITHIN(1e-3, 333.0f, s[25].yaw);
  TEST_ASSERT_EQUAL(2, s[68].ring);
  Limits l;
  std::string err;
  TEST_ASSERT_TRUE(validateProfile(p, l, err));
  p.ringSteps = {15.0f, 0.5f};
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  p.ringSteps = {15.0f, 0.0f, 24.0f, 10.0f};
  TEST_ASSERT_FALSE(validateProfile(p, l, err));
  // JSON round trip keeps ring_steps; absent stays empty
  p.ringSteps = {15.0f, 0.0f, 24.0f};
  JsonDocument doc;
  profileToJson(p, doc.to<JsonObject>());
  Profile q;
  TEST_ASSERT_TRUE(profileFromJson(doc.as<JsonVariantConst>(), q, err));
  TEST_ASSERT_EQUAL(3, (int)q.ringSteps.size());
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 24.0f, q.ringSteps[2]);
  Profile r;
  r.rings = {0.0f};
  JsonDocument d2;
  profileToJson(r, d2.to<JsonObject>());
  TEST_ASSERT_TRUE(d2["ring_steps"].isNull());
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_steps_per_deg);
  RUN_TEST(test_round_trip);
  RUN_TEST(test_clamp);
  RUN_TEST(test_default_stop_count);
  RUN_TEST(test_serpentine_order);
  RUN_TEST(test_non_serpentine_order);
  RUN_TEST(test_uneven_step);
  RUN_TEST(test_move_time);
  RUN_TEST(test_eta);
  RUN_TEST(test_builtins_valid);
  RUN_TEST(test_invalid_profiles);
  RUN_TEST(test_json_round_trip);
  RUN_TEST(test_json_rejects);
  RUN_TEST(test_ring_steps);
  return UNITY_END();
}
