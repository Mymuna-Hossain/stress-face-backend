from django.urls import path
from .views import face_stress_analysis

urlpatterns = [
    path(
        "face-analysis/",
        face_stress_analysis,
        name="face-analysis"
    ),
]
