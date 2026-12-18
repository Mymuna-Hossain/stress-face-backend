from django.urls import path
from .views import FaceAnalysisView

urlpatterns = [
    path("face-analysis/", FaceAnalysisView.as_view(), name="face-analysis"),
]
