# Brand: Dual Logos (Baba-Specific Variant)

**Status:** Local customization (not in omni_social generator SSOT)
**Date:** 2026-10-02
**Purpose:** Special accommodation for iyou_baba to have different logos per theme.

## Deviation from Standard SSOT Behavior

Per `docs/ecosystem_shared/BRAND_ASSET_STANDARDIZATION_SPEC.md`, the canonical generator (`scripts/generate_templates.py` in `omni_social`) determines logo mode by filesystem detection:
- If `logo_square_light.png` + `logo_square_dark.png` both exist → DUAL mode
- But the SSOT implementation details and when this applies fleet-wide are still being rolled out

For **iyou_baba ONLY**, we manually modified the template files to explicitly render both logo variants with CSS theme switching, instead of relying on the generator.

## Asset Files Created

- `static/img/logo_square_light.png` - Blue star on blue background (original logo, used in light mode)
- `static/img/logo_square_dark.png` - Tag glyph (🏷️) rendered as image with blue-themed styling (used in dark mode)

Note: `static/img/logo_square.png` remains as a copy of the light variant for favicon/PWA compatibility.

## Manual Template Modifications

### `templates/includes/_standard_header.html` (line ~31-35)
**Before:** Glyph div with 🏷️
```html
<div class="w-11 h-11 sm:w-12 sm:h-12 rounded-xl bg-blue-500/10 dark:bg-blue-500/20 border border-blue-500/30 dark:border-blue-500/50 flex items-center justify-center text-blue-600 dark:text-blue-400 font-extrabold text-xl sm:text-2xl shadow-sm shrink-0 group-hover:scale-105 transition-transform duration-150 select-none">
  <span>🏷️</span>
</div>
```

**After:** Dual logos with CSS visibility
```html
<img src="{% static 'img/logo_square_light.png' %}" alt="baba" class="w-11 h-11 sm:w-12 sm:h-12 aspect-square rounded-xl object-contain shadow-sm border border-slate-200 dark:border-slate-800 shrink-0 group-hover:scale-105 transition-transform duration-150 block dark:hidden" />
<img src="{% static 'img/logo_square_dark.png' %}" alt="baba" class="w-11 h-11 sm:w-12 sm:h-12 aspect-square rounded-xl object-contain shadow-sm border border-slate-200 dark:border-slate-800 shrink-0 group-hover:scale-105 transition-transform duration-150 hidden dark:block" />
```

### `templates/includes/_footer.html` (line ~7-11)
Same dual-logo pattern applied to footer mascot area.

## Why This Is a Special Case

The SSOT generator in `omni_social/scripts/generate_templates.py` currently has logic that may override these files if regenerated. Since we were instructed **not to modify omni_social now**, we hardcoded this behavior in the local templates.

## Future Remediation

When modifying `omni_social/scripts/generate_templates.py` to fully implement the brand asset standardization spec:
1. Ensure detection logic properly handles baba's dual-logo case, OR
2. Add `baba` to an override/exception in the generator, OR  
3. Update generator to emit the exact dual-logo markup we want for baba

**Do not regenerate templates from omni_social for baba without first preserving these customizations.** If templates get wiped, reapply the changes above.
