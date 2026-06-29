from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Goal, GoalContribution
from .schemas import (
    contribution_detail_schema,
    contributions_list_create_schema,
    goal_detail_schema,
    goals_list_create_schema,
)
from .serializers import (
    GoalContributionCreateSerializer,
    GoalContributionResponseSerializer,
    GoalCreateSerializer,
    GoalResponseSerializer,
    GoalUpdateSerializer,
)
from .services import (
    add_contribution,
    archive_goal,
    create_goal,
    delete_contribution,
    list_goal_contributions,
    list_user_goals,
    update_goal,
)
from .types import GoalContributionCreateDTO, GoalCreateDTO

_TRUTHY = {"true", "1", "yes"}


@goals_list_create_schema
class GoalListCreateView(APIView):
    """
    Vista para listar y crear objetivos del usuario autenticado.
    `GET` admite `?include_archived=true` (default: solo activos).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        include_archived = (
            request.query_params.get("include_archived", "").lower() in _TRUTHY
        )
        qs = list_user_goals(request.user, include_archived=include_archived)
        return Response(GoalResponseSerializer(qs, many=True).data)

    def post(self, request):
        serializer = GoalCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        goal = create_goal(
            user=request.user,
            data=GoalCreateDTO(**serializer.validated_data),
        )
        return Response(
            GoalResponseSerializer(goal).data,
            status=status.HTTP_201_CREATED,
        )


@goal_detail_schema
class GoalDetailView(APIView):
    """Retrieve / update / archive (soft-delete) de un objetivo del usuario."""

    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk: int) -> Goal:
        try:
            return Goal.objects.select_related("linked_account").get(
                pk=pk, user=request.user
            )
        except Goal.DoesNotExist as exc:
            raise Http404("Objetivo no encontrado.") from exc

    def get(self, request, pk):
        goal = self._get_object(request, pk)
        return Response(GoalResponseSerializer(goal).data)

    def patch(self, request, pk):
        goal = self._get_object(request, pk)
        serializer = GoalUpdateSerializer(
            instance=goal,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        update_goal(goal, **serializer.validated_data)
        # Re-fetch para que linked_account se actualice en la response
        goal = self._get_object(request, pk)
        return Response(GoalResponseSerializer(goal).data)

    def delete(self, request, pk):
        """Soft-delete: archiva el objetivo (no borra el registro ni sus aportes)."""
        goal = self._get_object(request, pk)
        archive_goal(goal)
        return Response(status=status.HTTP_204_NO_CONTENT)


@contributions_list_create_schema
class ContributionListCreateView(APIView):
    """
    `GET /goals/{goal_id}/contributions/` → historial de aportes (más recientes primero).
    `POST /goals/{goal_id}/contributions/` → agrega un aporte y suma a `current_amount`.
    """

    permission_classes = [IsAuthenticated]

    def _get_goal(self, request, goal_id: int) -> Goal:
        try:
            return Goal.objects.get(pk=goal_id, user=request.user)
        except Goal.DoesNotExist as exc:
            raise Http404("Objetivo no encontrado.") from exc

    def get(self, request, goal_id):
        goal = self._get_goal(request, goal_id)
        qs = list_goal_contributions(goal)
        return Response(GoalContributionResponseSerializer(qs, many=True).data)

    def post(self, request, goal_id):
        goal = self._get_goal(request, goal_id)
        serializer = GoalContributionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contribution = add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(**serializer.validated_data),
        )
        return Response(
            GoalContributionResponseSerializer(contribution).data,
            status=status.HTTP_201_CREATED,
        )


@contribution_detail_schema
class ContributionDetailView(APIView):
    """
    `DELETE /goals/{goal_id}/contributions/{pk}/` → borra el aporte y revierte
    el impacto sobre `goal.current_amount` atómicamente.
    """

    permission_classes = [IsAuthenticated]

    def _get_contribution(self, request, goal_id: int, pk: int) -> GoalContribution:
        try:
            return GoalContribution.objects.get(
                pk=pk, goal_id=goal_id, goal__user=request.user
            )
        except GoalContribution.DoesNotExist as exc:
            raise Http404("Aporte no encontrado.") from exc

    def delete(self, request, goal_id, pk):
        contribution = self._get_contribution(request, goal_id, pk)
        delete_contribution(contribution)
        return Response(status=status.HTTP_204_NO_CONTENT)
