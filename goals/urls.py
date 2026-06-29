from django.urls import path

from .views import (
    ContributionDetailView,
    ContributionListCreateView,
    GoalDetailView,
    GoalListCreateView,
)

urlpatterns = [
    path("", GoalListCreateView.as_view(), name="goal_list_create"),
    path("<int:pk>/", GoalDetailView.as_view(), name="goal_detail"),
    # Aportes anidados bajo un objetivo
    path(
        "<int:goal_id>/contributions/",
        ContributionListCreateView.as_view(),
        name="goal_contribution_list_create",
    ),
    path(
        "<int:goal_id>/contributions/<int:pk>/",
        ContributionDetailView.as_view(),
        name="goal_contribution_detail",
    ),
]
