from django.contrib import admin

from .models import Goal, GoalContribution


class GoalContributionInline(admin.TabularInline):
    model = GoalContribution
    extra = 0
    fields = ("date", "amount", "note", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("-date",)


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "target_amount",
        "current_amount",
        "currency",
        "target_date",
        "is_archived",
        "user",
        "updated_at",
    )
    list_filter = ("currency", "is_archived", "user")
    search_fields = ("name", "description", "user__username", "user__email")
    autocomplete_fields = ("user", "linked_account")
    readonly_fields = ("current_amount", "created_at", "updated_at")
    list_editable = ("is_archived",)
    inlines = [GoalContributionInline]
    fieldsets = (
        (None, {"fields": ("user", "name", "description")}),
        (
            "Objetivo",
            {
                "fields": (
                    "target_amount",
                    "currency",
                    "current_amount",
                    "target_date",
                )
            },
        ),
        ("Apariencia", {"fields": ("icon", "color", "linked_account")}),
        ("Estado", {"fields": ("is_archived",)}),
        ("Metadatos", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(GoalContribution)
class GoalContributionAdmin(admin.ModelAdmin):
    list_display = ("goal", "amount", "date", "note", "created_at")
    list_filter = ("date", "goal__user")
    search_fields = ("goal__name", "note", "goal__user__username")
    autocomplete_fields = ("goal",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "date"
