"""In-memory state store.

Used for local development, automated tests, and the seeded killer demo. Holds
everything in process-local dicts. Not durable across restarts — that's fine for
the hackathon demo; production uses :mod:`app.store.firestore_store`.
"""

from __future__ import annotations

from app.models import Action, Commitment, Plan, RiskScore, User
from app.store.base import Store


class MemoryStore(Store):
    """A simple, thread-naive in-process implementation of :class:`Store`."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._commitments: dict[str, Commitment] = {}
        self._plans: dict[str, Plan] = {}  # keyed by commitment_id
        self._actions: dict[str, Action] = {}
        self._risk: dict[str, list[RiskScore]] = {}  # commitment_id -> scores
        self._credentials: dict[str, str] = {}  # user_id -> encrypted blob

    # ---- Users ----
    def save_user(self, user: User) -> User:
        self._users[user.id] = user
        return user

    def get_user(self, user_id: str) -> User | None:
        return self._users.get(user_id)

    def get_user_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)

    def list_users(self) -> list[User]:
        return list(self._users.values())

    # ---- Commitments ----
    def save_commitment(self, commitment: Commitment) -> Commitment:
        self._commitments[commitment.id] = commitment
        return commitment

    def get_commitment(self, commitment_id: str) -> Commitment | None:
        return self._commitments.get(commitment_id)

    def list_commitments(self, user_id: str) -> list[Commitment]:
        items = [c for c in self._commitments.values() if c.user_id == user_id]
        # Soonest hard deadline first; undated commitments sort last.
        return sorted(items, key=lambda c: (c.hard_deadline is None, c.hard_deadline or c.created_at))

    def delete_commitment(self, commitment_id: str) -> None:
        self._commitments.pop(commitment_id, None)
        self._plans.pop(commitment_id, None)
        self._risk.pop(commitment_id, None)

    # ---- Plans ----
    def save_plan(self, plan: Plan) -> Plan:
        self._plans[plan.commitment_id] = plan
        return plan

    def get_plan_for_commitment(self, commitment_id: str) -> Plan | None:
        return self._plans.get(commitment_id)

    # ---- Actions ----
    def save_action(self, action: Action) -> Action:
        self._actions[action.id] = action
        return action

    def get_action(self, action_id: str) -> Action | None:
        return self._actions.get(action_id)

    def list_actions(self, user_id: str) -> list[Action]:
        items = [a for a in self._actions.values() if a.user_id == user_id]
        return sorted(items, key=lambda a: a.created_at, reverse=True)

    # ---- Risk history ----
    def add_risk_score(self, score: RiskScore) -> RiskScore:
        self._risk.setdefault(score.commitment_id, []).append(score)
        return score

    def list_risk_history(self, commitment_id: str) -> list[RiskScore]:
        return list(self._risk.get(commitment_id, []))

    # ---- OAuth credentials ----
    def save_credentials(self, user_id: str, encrypted_blob: str) -> None:
        self._credentials[user_id] = encrypted_blob

    def get_credentials(self, user_id: str) -> str | None:
        return self._credentials.get(user_id)

    def delete_credentials(self, user_id: str) -> None:
        self._credentials.pop(user_id, None)

    # ---- Lifecycle ----
    def reset_user_data(self, user_id: str) -> None:
        for cid in [c.id for c in self.list_commitments(user_id)]:
            self.delete_commitment(cid)
        for aid in [a.id for a in self.list_actions(user_id)]:
            self._actions.pop(aid, None)
