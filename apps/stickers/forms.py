from __future__ import annotations

import re

from django import forms
from django.utils.text import slugify

from apps.stickers.models import StickerPack


class StickerPackForm(forms.ModelForm):
    slug = forms.CharField(
        max_length=140,
        required=False,
        help_text="URL-friendly identifier. Auto-generated from title if left blank.",
        widget=forms.TextInput(
            attrs={
                "class": "w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 font-mono text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none",
                "placeholder": "e.g. cyber-vibes",
            }
        ),
    )

    class Meta:
        model = StickerPack
        fields = ["title", "slug", "description", "is_public"]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none",
                    "placeholder": "e.g. Cyber Vibes 2026",
                    "required": True,
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none",
                    "rows": 3,
                    "placeholder": "Describe the theme, aesthetic, or intended use of this collection...",
                }
            ),
            "is_public": forms.CheckboxInput(
                attrs={
                    "class": "w-4 h-4 text-blue-600 rounded border-slate-300 dark:border-slate-700 focus:ring-blue-500 dark:bg-slate-900",
                }
            ),
        }

    def clean_slug(self) -> str:
        slug = self.cleaned_data.get("slug")
        title = self.cleaned_data.get("title", "")
        if not slug:
            slug = slugify(title)
        else:
            slug = slugify(slug)

        if not slug:
            raise forms.ValidationError("A valid slug is required.")

        # Ensure slug contains only alphanumeric characters and hyphens
        if not re.match(r"^[a-z0-9-]+$", slug):
            raise forms.ValidationError("Slug may only contain lowercase letters, numbers, and hyphens.")

        # Check uniqueness against existing packs
        existing = StickerPack.objects.filter(slug=slug)
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise forms.ValidationError(f"The slug '{slug}' is already taken. Please choose another.")

        return slug
