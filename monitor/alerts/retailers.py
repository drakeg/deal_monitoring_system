from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from .models import Retailer

class RetailerForm(forms.ModelForm):
    class Meta:
        model = Retailer
        fields = ["name", "website", "enabled"]

@login_required
@require_http_methods(["GET", "POST"])
def retailers(request, pk=None):
    owned = Retailer.objects.filter(owner=request.user)
    retailer = get_object_or_404(owned, pk=pk) if pk is not None else None
    form = RetailerForm(request.POST if request.method == "POST" else None, instance=retailer)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
        return redirect("retailers")
    return render(request, "retailers.html", {"form": form, "retailers": owned.order_by("name", "pk"), "editing": retailer})
