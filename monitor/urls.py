from django.contrib import admin
from django.urls import path, include
from alerts.views import dashboard, delete_alert
urlpatterns = [path("", dashboard), path("alerts/<int:pk>/delete/", delete_alert), path("accounts/", include("django.contrib.auth.urls")), path("admin/", admin.site.urls)]

from alerts.campaigns import campaigns, toggle_campaign
urlpatterns += [path("campaigns/", campaigns, name="campaigns"), path("campaigns/<int:pk>/toggle/", toggle_campaign, name="toggle_campaign")]

from alerts.deals import deals
urlpatterns += [path("campaigns/<int:pk>/deals/", deals, name="deals")]

from alerts.scans import scan
urlpatterns += [path("campaigns/<int:pk>/scan/", scan, name="scan")]

from alerts.category_import import category_import
urlpatterns += [path("campaigns/<int:pk>/import/", category_import, name="category_import")]

from alerts.history import history
urlpatterns += [path("deals/<int:pk>/history/", history, name="deal_history")]

from alerts.retailers import retailers
urlpatterns += [path("retailers/", retailers, name="retailers"), path("retailers/<int:pk>/edit/", retailers, name="edit_retailer")]
