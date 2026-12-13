# Slice every plate (13 Dec 2026 set). turntable and platter_250 are written as two-colour
# Studio projects (.3mf, slice in Studio). Run from the repo root: powershell -File tools/slice_all.ps1
$s = "cad/out/stl"
$plates = [ordered]@{
  "tests"         = @("coupon_plate", "coupon_gear15", "coupon_gear20", "pl_pin", "pl_pin", "coupon_bay_test", "coupon_bay_plug")
  "turntable"     = @("yaw_housing", "yaw_pinion", "platter_hub_gear", "platter_disc", "platter_inlay")
  "gearbox"       = @("pl_sun", "pl_planet", "pl_planet", "pl_planet", "pl_carrier", "pl_carrier_cap", "pl_ring_a", "pl_ring_b", "pl_pin", "pl_pin", "pl_pin")
  "pitch_arms"    = @("cradle_arm_r", "cradle_arm_l")
  "upright_drive" = @("upright_drive")
  "upright_idle"  = @("upright_idle")
  "pitch_small"   = @("counterweight", "pitch_stop", "knob_m4", "knob_m4", "knob_m4", "knob_m4", "hall_home_pitch", "yaw_switch_mount", "yaw_mesh_jig", "cable_clip", "cable_clip", "cable_clip", "cable_clip", "cable_clip", "cable_clip", "cable_clip", "cable_clip")
  "camera_rail"   = @("camera_rail")
  "camera_post"   = @("camera_carriage", "camera_column", "head_block", "arca_jaw", "knob_m4", "knob_m4", "knob_m4")
  "cradle"        = @("cradle_jaw", "cradle_jaw_spring", "pol_clip", "pol_ring", "pol_retainer")
  "cradle_spine"  = @("cradle_spine")
  "cradle_uni"    = @("cradle_jaw_uni", "cradle_jaw_spring_uni")
  "polariser_arm" = @("pol_arm_post_uni", "pol_arm_bar_uni", "pol_ring", "pol_retainer")
  "lights"        = @("light_foot", "light_foot", "light_post", "light_post", "light_plate", "light_plate", "polariser_sleeve", "polariser_sleeve", "polariser_bezel", "polariser_bezel")
  "electronics"   = @("ebox_tray", "ebox_lid")
  "platter_250"   = @("platter_disc_250", "platter_inlay_250")
  "holders"       = @("socket_boss", "holder_hex_key", "centring_gauge", "level_plug")
  "holders_extra" = @("holder_cup", "holder_collet_3", "holder_collet_5", "holder_collet_8", "collet_collar", "holder_clamp")
  "bay_v3"        = @("coupon_bay_test_v3")
}
foreach ($p in $plates.Keys) {
  $files = @($plates[$p] | ForEach-Object { "$s/$_.stl" })   # @(): a one-part plate must stay a list
  python tools/slice.py $p @files
}
