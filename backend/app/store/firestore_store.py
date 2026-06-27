"""Google Cloud Firestore state store (production backend).

Each domain object is serialized with pydantic's JSON mode and stored as a
document. ``google-cloud-firestore`` is imported lazily so local development and
tests run without the dependency or GCP credentials.

Google technology: Cloud Firestore (serverless NoSQL).
"""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.logging_config import get_logger
from app.models import Action, Commitment, Plan, RiskScore, User
from app.store.base import Store

log = get_logger("store.firestore")

# Collection names (mirror ARCHITECTURE.md).
USERS = "users"
COMMITMENTS = "commitments"
PLANS = "plans"  # doc id == commitment_id
ACTIONS = "actions"
RISK = "risk_history"
CREDENTIALS = "oauth_credentials"  # doc id == user_id, holds the encrypted blob


class FirestoreStore(Store):
    """Firestore-backed implementation of :class:`Store`."""

    def __init__(self) -> None:
        from google.cloud import firestore  # lazy import

        project = settings.google_cloud_project or None
        self._db = firestore.Client(project=project)
        log.info("Firestore store initialized (project=%s)", project or "default")

    # ---- serialization helpers ----
    @staticmethod
    def _dump(model: Any) -> dict:
        return model.model_dump(mode="json")

    # ---- Users ----
    def save_user(self, user: User) -> User:
        self._db.collection(USERS).document(user.id).set(self._dump(user))
        return user

    def get_user(self, user_id: str) -> User | None:
        doc = self._db.collection(USERS).document(user_id).get()
        return User.model_validate(doc.to_dict()) if doc.exists else None

    def get_user_by_email(self, email: str) -> User | None:
        docs = self._db.collection(USERS).where("email", "==", email).limit(1).stream()
        for doc in docs:
            return User.model_validate(doc.to_dict())
        return None

    def list_users(self) -> list[User]:
        return [User.model_validate(d.to_dict()) for d in self._db.collection(USERS).stream()]

    # ---- Commitments ----
    def save_commitment(self, commitment: Commitment) -> Commitment:
        self._db.collection(COMMITMENTS).document(commitment.id).set(self._dump(commitment))
        return commitment

    def get_commitment(self, commitment_id: str) -> Commitment | None:
        doc = self._db.collection(COMMITMENTS).document(commitment_id).get()
        return Commitment.model_validate(doc.to_dict()) if doc.exists else None

    def list_commitments(self, user_id: str) -> list[Commitment]:
        docs = self._db.collection(COMMITMENTS).where("user_id", "==", user_id).stream()
        items = [Commitment.model_validate(d.to_dict()) for d in docs]
        return sorted(items, key=lambda c: (c.hard_deadline is None, c.hard_deadline or c.created_at))

    def delete_commitment(self, commitment_id: str) -> None:
        self._db.collection(COMMITMENTS).document(commitment_id).delete()
        self._db.collection(PLANS).document(commitment_id).delete()

    # ---- Plans ----
    def save_plan(self, plan: Plan) -> Plan:
        self._db.collection(PLANS).document(plan.commitment_id).set(self._dump(plan))
        return plan

    def get_plan_for_commitment(self, commitment_id: str) -> Plan | None:
        doc = self._db.collection(PLANS).document(commitment_id).get()
        return Plan.model_validate(doc.to_dict()) if doc.exists else None

    # ---- Actions ----
    def save_action(self, action: Action) -> Action:
        self._db.collection(ACTIONS).document(action.id).set(self._dump(action))
        return action

    def get_action(self, action_id: str) -> Action | None:
        doc = self._db.collection(ACTIONS).document(action_id).get()
        return Action.model_validate(doc.to_dict()) if doc.exists else None

    def list_actions(self, user_id: str) -> list[Action]:
        docs = self._db.collection(ACTIONS).where("user_id", "==", user_id).stream()
        items = [Action.model_validate(d.to_dict()) for d in docs]
        return sorted(items, key=lambda a: a.created_at, reverse=True)

    # ---- Risk history ----
    def add_risk_score(self, score: RiskScore) -> RiskScore:
        self._db.collection(RISK).document(score.id).set(self._dump(score))
        return score

    def list_risk_history(self, commitment_id: str) -> list[RiskScore]:
        docs = self._db.collection(RISK).where("commitment_id", "==", commitment_id).stream()
        items = [RiskScore.model_validate(d.to_dict()) for d in docs]
        return sorted(items, key=lambda s: s.computed_at)

    # ---- OAuth credentials ----
    def save_credentials(self, user_id: str, encrypted_blob: str) -> None:
        self._db.collection(CREDENTIALS).document(user_id).set({"blob": encrypted_blob})

    def get_credentials(self, user_id: str) -> str | None:
        doc = self._db.collection(CREDENTIALS).document(user_id).get()
        return doc.to_dict().get("blob") if doc.exists else None

    def delete_credentials(self, user_id: str) -> None:
        self._db.collection(CREDENTIALS).document(user_id).delete()

    # ---- Lifecycle ----
    def reset_user_data(self, user_id: str) -> None:
        for commitment in self.list_commitments(user_id):
            self.delete_commitment(commitment.id)
            for score in self.list_risk_history(commitment.id):
                self._db.collection(RISK).document(score.id).delete()
        for action in self.list_actions(user_id):
            self._db.collection(ACTIONS).document(action.id).delete()
