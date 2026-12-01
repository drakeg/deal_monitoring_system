"""Import an operator-authorized category HTML export without network access."""
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from urllib.parse import urljoin, urlsplit
from scrapling import Selector
from .models import Campaign
from .observations import record_deal
from .deals import DealForm
from .live_fetch import fetch_category, approved_category
from .collection_lock import collection_lock
from .source_cooldown import reserve_request, SourceCoolingDown

SELECTOR_FIELDS = ("item_selector", "title_selector", "price_selector", "reference_selector", "url_selector")

def source_presets():
    # Deployment-controlled mappings, never user-supplied executable code.
    return getattr(settings, "CATEGORY_SOURCE_PRESETS", {})

class CategoryImportForm(forms.Form):
    preset = forms.ChoiceField(required=False, label="Retailer source preset")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["preset"].choices = [("", "Custom selectors")] + [
            (key, value["label"]) for key, value in source_presets().items()
        ]
        for field in SELECTOR_FIELDS:
            self.fields[field].required = False

    listing_url = forms.URLField(max_length=2000, assume_scheme="https")
    html = forms.CharField(widget=forms.Textarea, max_length=500000, required=False)
    live = forms.BooleanField(required=False, label="Fetch operator-approved live category URL")
    item_selector = forms.CharField(max_length=200)
    title_selector = forms.CharField(max_length=200)
    price_selector = forms.CharField(max_length=200)
    reference_selector = forms.CharField(max_length=200)
    url_selector = forms.CharField(max_length=200)
    authorized = forms.BooleanField(label="I have permission to collect and use this retailer category")

    def clean(self):
        data = super().clean()
        preset = source_presets().get(data.get("preset"))
        if preset:
            if data.get("listing_url") != preset["listing_url"]:
                self.add_error("listing_url", "Use the exact listing URL configured for this preset.")
            for field in SELECTOR_FIELDS:
                data[field] = preset[field]
        for field in SELECTOR_FIELDS:
            if not data.get(field):
                self.add_error(field, "Required when no preset supplies this selector.")
        if bool(data.get('html')) == bool(data.get('live')):
            raise forms.ValidationError('Choose either an HTML export or live collection.')
        return data

    def clean_listing_url(self):
        url = self.cleaned_data["listing_url"]
        p = urlsplit(url)
        if p.scheme != "https" or not p.hostname or p.username or p.password:
            raise forms.ValidationError("Use an HTTPS listing URL without credentials.")
        return url

def candidates(data):
    page = Selector(content=data["html"])
    origin = urlsplit(data["listing_url"])
    seen = set()
    for item in page.css(data["item_selector"])[:500]:
        def value(key):
            return str(item.css(data[key + "_selector"]).get() or "").strip()
        raw = value("url")
        if not raw:
            continue
        url = urljoin(data["listing_url"], raw)
        target = urlsplit(url)
        if target.scheme != "https" or target.netloc != origin.netloc:
            continue
        url = target._replace(fragment="").geturl()
        if url in seen:
            continue
        form = DealForm({"title": value("title"), "url": url, "price": value("price").removeprefix("$").replace(",", ""), "reference_price": value("reference").removeprefix("$").replace(",", "")})
        if form.is_valid():
            seen.add(url)
            yield form.cleaned_data

@login_required
def category_import(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk, owner=request.user)
    if request.method == "POST" and request.POST.get("action") == "remove_source":
        with collection_lock() as acquired:
            if not acquired:
                return render(request, "category_import.html", {
                    "campaign": campaign, "form": CategoryImportForm(initial=campaign.category_source),
                    "presets": source_presets(), "source_busy": True,
                }, status=409)
            Campaign.objects.filter(pk=campaign.pk, owner=request.user).update(category_source={})
        return redirect("deals", campaign.pk)
    form = CategoryImportForm(request.POST if request.method == "POST" else None, initial=campaign.category_source)
    count = None
    if request.method == "POST" and form.is_valid():
        with collection_lock() as acquired:
            if not acquired:
                form.add_error(None, "Another category collection is active. Try again later.")
            else:
                try:
                    data = dict(form.cleaned_data)
                    if data['live']:
                        approved_category(data['listing_url'])
                        reserve_request(data['listing_url'])
                        data['html'] = fetch_category(data['listing_url'])
                    rows = list(candidates(data))
                except SourceCoolingDown as exc:
                    form.add_error(None, str(exc))
                except Exception:
                    form.add_error(None, "Unable to retrieve or parse category HTML. Check approval, availability and selectors.")
                else:
                    with transaction.atomic():
                        for row in rows:
                            record_deal(campaign, row, "live" if data["live"] else "html_export")
                        if data['live']:
                            campaign.category_source = {key: data[key] for key in ('listing_url', 'item_selector', 'title_selector', 'price_selector', 'reference_selector', 'url_selector')}
                            campaign.save(update_fields=['category_source'])
                    count = len(rows)
    return render(request, "category_import.html", {"campaign": campaign, "form": form, "count": count, "presets": source_presets()})
