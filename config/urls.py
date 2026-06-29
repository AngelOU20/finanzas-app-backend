"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Rutas para la documentación de la API con drf-spectacular
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Ruta para el panel de administración de Django
    path("admin/", admin.site.urls),
    # Incluimos las URLs de la aplicación de usuarios bajo el prefijo 'api/v0/users/'
    path("api/v0/users/", include("users.urls")),
    # Menú de navegación dinámico, consumido por el frontend para hidratar el sidebar
    path("api/v0/menu/", include("navigation.urls")),
    # Categorías de movimientos financieros (ingresos / gastos) por usuario
    path("api/v0/categories/", include("categories.urls")),
    # Cuentas (bancarias, efectivo, tarjetas, ahorros) por usuario
    path("api/v0/accounts/", include("accounts.urls")),
    # Transacciones: ingresos, gastos y transferencias entre cuentas
    path("api/v0/transactions/", include("transactions.urls")),
    # Presupuestos: límite mensual por categoría con consumo calculado server-side
    path("api/v0/budgets/", include("budgets.urls")),
    # Objetivos de ahorro con aportes (Goal + GoalContribution)
    path("api/v0/goals/", include("goals.urls")),
]
