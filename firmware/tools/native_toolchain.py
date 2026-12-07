# PlatformIO extra script for env:native on Windows: put the MinGW toolchain
# that PlatformIO downloads (platform_packages) on PATH, so the unit tests
# build without a system-wide gcc.
import os
import sys

Import("env")  # noqa: F821  (provided by PlatformIO/SCons)

if sys.platform.startswith("win"):
    pkg = os.path.join(env.subst("$PROJECT_PACKAGES_DIR"), "toolchain-gccmingw32", "bin")
    if os.path.isdir(pkg):
        env.PrependENVPath("PATH", pkg)
    # Link the runtime in, so the test exe doesn't pick up a mismatched
    # 64-bit libstdc++ DLL from elsewhere on PATH (e.g. Git for Windows).
    env.Append(LINKFLAGS=["-static", "-static-libgcc", "-static-libstdc++"])
