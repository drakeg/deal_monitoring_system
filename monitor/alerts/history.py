from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET
from django.db.models import Min
from .models import Deal

@login_required
@require_GET
def history(request, pk):
    deal = get_object_or_404(Deal.objects.select_related("campaign"), pk=pk, campaign__owner=request.user)
    observations = list(deal.observations.all()[:100])
    latest = observations[0] if observations else None
    previous_low = None
    drop = None
    if latest and latest.source == "live":
        previous_low = deal.observations.filter(source="live", observed_at__lt=latest.observed_at, price__gt=0).aggregate(low=Min("price"))["low"]
        if previous_low is not None:
            drop = (previous_low - latest.price) * 100 / previous_low
    return render(request, "history.html", {"deal": deal, "observations": observations, "previous_low": previous_low, "drop": drop})
