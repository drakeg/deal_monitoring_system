from django.test import SimpleTestCase, override_settings
from .category_import import CategoryImportForm

PRESET = {"label":"Example export", "listing_url":"https://example.com/sale", "item_selector":".product", "title_selector":"h2::text", "price_selector":".price::text", "reference_selector":".regular::text", "url_selector":"a::attr(href)"}

@override_settings(CATEGORY_SOURCE_PRESETS={"example": PRESET})
class PresetTests(SimpleTestCase):
    def test_preset_supplies_selectors_and_rejects_other_url(self):
        data = {"preset":"example", "listing_url":PRESET["listing_url"], "html":"<html></html>", "authorized":True}
        form = CategoryImportForm(data)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["item_selector"], ".product")
        data["listing_url"] = "https://example.com/other"
        self.assertFalse(CategoryImportForm(data).is_valid())
        data["preset"] = ""
        self.assertFalse(CategoryImportForm(data).is_valid())
