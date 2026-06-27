"""Abstract state store interface.

Kamal persists five logical collections: users, commitments, plans, actions,
and risk_history. The rest of the app depends only on this interface, so we can
swap the in-memory store (dev/demo) for Firestore (prod) with no call-site
changes. Methods are synchronous for simplicity; implementations are expected to
be fast (in-memory dict or a single Firestore round-trip).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models import Action, Commitment, Plan, RiskScore, User


class Store(ABC):
    """Persistence contract for all Kamal domain objects."""

    # ---- Users ----
    @abstractmethod
    def save_user(self, user: User) -> User: ...

    @abstractmethod
    def get_user(self, user_id: str) -> User | None: ...

    @abstractmethod
    def get_user_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def list_users(self) -> list[User]: ...

    # ---- Commitments ----
    @abstractmethod
    def save_commitment(self, commitment: Commitment) -> Commitment: ...

    @abstractmethod
    def get_commitment(self, commitment_id: str) -> Commitment | None: ...

    @abstractmethod
    def list_commitments(self, user_id: str) -> list[Commitment]: ...

    @abstractmethod
    def delete_commitment(self, commitment_id: str) -> None: ...

    # ---- Plans ----
    @abstractmethod
    def save_plan(self, plan: Plan) -> Plan: ...

    @abstractmethod
    def get_plan_for_commitment(self, commitment_id: str) -> Plan | None: ...

    # ---- Actions (the autonomy audit trail) ----
    @abstractmethod
    def save_action(self, action: Action) -> Action: ...

    @abstractmethod
    def get_action(self, action_id: str) -> Action | None: ...

    @abstractmethod
    def list_actions(self, user_id: str) -> list[Action]: ...

    # ---- Risk history (time-series powering the Risk Radar) ----
    @abstractmethod
    def add_risk_score(self, score: RiskScore) -> RiskScore: ...

    @abstractmethod
    def list_risk_history(self, commitment_id: str) -> list[RiskScore]: ...

    # ---- OAuth credentials (stored as an opaque encrypted blob per user) ----
    @abstractmethod
    def save_credentials(self, user_id: str, encrypted_blob: str) -> None: ...

    @abstractmethod
    def get_credentials(self, user_id: str) -> str | None: ...

    @abstractmethod
    def delete_credentials(self, user_id: str) -> None: ...

    # ---- Lifecycle ----
    @abstractmethod
    def reset_user_data(self, user_id: str) -> None:
        """Delete all commitments/plans/actions/risk for a user (demo reset)."""
