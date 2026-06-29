from django.urls import path

from .views import (
    BudgetDetailView,
    BudgetListCreateView,
    BudgetTransactionsView,
)

urlpatterns = [
    path("", BudgetListCreateView.as_view(), name="budget_list_create"),
    path("<int:pk>/", BudgetDetailView.as_view(), name="budget_detail"),
    path(
        "<int:pk>/transactions/",
        BudgetTransactionsView.as_view(),
        name="budget_transactions",
    ),
]
