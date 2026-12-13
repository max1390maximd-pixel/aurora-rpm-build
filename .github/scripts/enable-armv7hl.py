#!/usr/bin/env python3
"""Patch the upstream Aurora packaging kit with armv7hl/arm32 support."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
build = root / "scripts/build_x86_64_rpm.sh"
common = root / "scripts/lib/common.sh"

def replace_once(path, old, new):
    data = path.read_text(encoding="utf-8")
    n = data.count(old)
    if n != 1:
        raise SystemExit(f"{path}: expected one patch anchor, found {n}: {old[:90]!r}")
    path.write_text(data.replace(old, new, 1), encoding="utf-8")

replace_once(build, "godot-to-aurora — сборка RPM x86_64 или aarch64 для Aurora OS",
             "godot-to-aurora — сборка RPM x86_64, aarch64 или armv7hl для Aurora OS")
replace_once(build, "build_x86_64_rpm.sh [--arch x86_64|aarch64] [опции]",
             "build_x86_64_rpm.sh [--arch x86_64|aarch64|armv7hl] [опции]")
replace_once(build, "      --arch ARCH          x86_64 (эмулятор, по умолчанию) или aarch64.",
             "      --arch ARCH          x86_64 (эмулятор), aarch64 или armv7hl.")
replace_once(build, "  AURORA_TEMPLATE_AARCH64=FILE    Шаблон auroraos_release.arm64.",
             "  AURORA_TEMPLATE_AARCH64=FILE    Шаблон auroraos_release.arm64.\n  AURORA_TEMPLATE_ARMV7HL=FILE    Шаблон auroraos_release.arm32.")
old_arch = """\taarch64)
		TEMPLATE_ARCH="aarch64"
		TEMPLATE_ASSET="auroraos_release.arm64"
		RPM_TARGET="aarch64-meego-linux-gnu"
		RPM_ARCH="aarch64"
		;;
\t*)"""
new_arch = """\taarch64)
		TEMPLATE_ARCH="aarch64"
		TEMPLATE_ASSET="auroraos_release.arm64"
		RPM_TARGET="aarch64-meego-linux-gnu"
		RPM_ARCH="aarch64"
		;;
\tarmv7hl)
		TEMPLATE_ARCH="arm32"
		TEMPLATE_ASSET="auroraos_release.arm32"
		RPM_TARGET="armv7hl-meego-linux-gnu"
		RPM_ARCH="armv7hl"
		;;
\t*)"""
replace_once(build, old_arch, new_arch)
replace_once(build,
    'kit_die "неподдерживаемый --arch \x27$TARGET_ARCH\x27 (используйте x86_64 или aarch64)"',
    'kit_die "неподдерживаемый --arch \x27$TARGET_ARCH\x27 (используйте x86_64, aarch64 или armv7hl)"')
replace_once(build, "Скачайте готовый auroraos_release.arm64 через scripts/fetch_engine.sh.",
             "Скачайте готовый auroraos_release.arm32/arm64 из релиза Aurora Godot.")

replace_once(common,
"""case "$want" in
		x86_64|aarch64) ;;
		*) kit_err "неизвестная архитектура шаблона: $want (ожидается x86_64 или aarch64)"; return 1 ;;
	esac""",
"""case "$want" in
		x86_64|aarch64|arm32) ;;
		*) kit_err "неизвестная архитектура шаблона: $want (ожидается x86_64, aarch64 или arm32)"; return 1 ;;
	esac""")
replace_once(common, 'local path="$1" want="$2" machine="" actual=""',
             'local path="$1" want="$2" machine="" actual="" elf_class="" flags=""')
replace_once(common,
"""machine="$(LC_ALL=C readelf -h -- "$path" 2>/dev/null \\
		| awk -F: '/Machine:/ { sub(/^[[:space:]]+/, "", $2); print $2; exit }')"
	case "$machine" in""",
"""machine="$(LC_ALL=C readelf -h -- "$path" 2>/dev/null \\
		| awk -F: '/Machine:/ { sub(/^[[:space:]]+/, "", $2); print $2; exit }')"
	elf_class="$(LC_ALL=C readelf -h -- "$path" 2>/dev/null | awk -F: '/Class:/ { gsub(/[[:space:]]/, "", $2); print $2; exit }')"
	flags="$(LC_ALL=C readelf -h -- "$path" 2>/dev/null | awk -F: '/Flags:/ { print $2; exit }')"
	case "$machine" in""")
replace_once(common, '*AArch64*|*aarch64*) actual="aarch64" ;;\n\t\t*)',
             '*AArch64*|*aarch64*) actual="aarch64" ;;\n\t\t*ARM*) actual="arm32" ;;\n\t\t*)')
replace_once(common,
"""if [[ "$actual" != "$want" ]]; then
		kit_err "шаблон $path собран для $actual, а нужен $want"
		return 1
	fi
	return 0""",
"""if [[ "$actual" != "$want" ]]; then
		kit_err "шаблон $path собран для $actual, а нужен $want"
		return 1
	fi
	if [[ "$want" == "arm32" ]]; then
		[[ "$elf_class" == "ELF32" ]] || { kit_err "armv7hl шаблон должен быть ELF32, получено: $elf_class"; return 1; }
		[[ "$flags" == *"hard-float ABI"* ]] || { kit_err "ARM шаблон не помечен как hard-float ABI: $flags"; return 1; }
	fi
	return 0""")
replace_once(common,
"""aarch64|arm64|arm64-v8a)
			arch="aarch64"
			env_var="AURORA_TEMPLATE_AARCH64"
			name="auroraos_${mode}.arm64"
			;;
		*)""",
"""aarch64|arm64|arm64-v8a)
			arch="aarch64"
			env_var="AURORA_TEMPLATE_AARCH64"
			name="auroraos_${mode}.arm64"
			;;
		armv7hl|arm32|armv7)
			arch="arm32"
			env_var="AURORA_TEMPLATE_ARMV7HL"
			name="auroraos_${mode}.arm32"
			;;
		*)""")
print("ARMv7HL support patch applied.")
