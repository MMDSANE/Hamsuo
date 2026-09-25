"""
Realtime WebSocket Consumer
===========================

مسئول مدیریت اتصال WebSocket کاربران HAMSUO.

Authentication:
    JWT از طریق Query String:

        ws://<host>/ws/realtime/?token=<JWT>

Group Membership:
    DRIVER    -> driver_<user_id>
    PASSENGER -> passenger_<user_id>
    ADMIN     -> admin_safety

این Consumer فعلاً فقط Server -> Client است.
"""

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from realtime.services import (
    ADMIN_SAFETY_GROUP,
    driver_group,
    passenger_group,
)


@database_sync_to_async
def authenticate_from_token(token: str):
    """
    Validate JWT and return the active User.

    Returns:
        User | None
    """
    try:
        validated_token = AccessToken(token)
        user_id = validated_token["user_id"]

        return User.objects.get(
            pk=user_id,
            is_active=True,
        )

    except Exception:
        return None


class RealtimeConsumer(AsyncJsonWebsocketConsumer):
    """
    Main WebSocket consumer for HAMSUO realtime events.
    """

    async def connect(self):
        token = self._get_token_from_query_string()

        if not token:
            await self.close(code=4001)
            return

        user = await authenticate_from_token(token)

        if user is None:
            await self.close(code=4001)
            return

        group = self._get_user_group(user)

        if group is None:
            await self.close(code=4003)
            return

        self.user = user
        self.groups_joined = [group]

        await self.channel_layer.group_add(
            group,
            self.channel_name,
        )

        await self.accept()

    async def disconnect(self, close_code):
        for group in getattr(self, "groups_joined", []):
            await self.channel_layer.group_discard(
                group,
                self.channel_name,
            )

    async def receive_json(self, content, **kwargs):
        """
        Client -> Server messages are not handled yet.

        Realtime is currently Server -> Client only.
        """
        pass

    async def realtime_event(self, event):
        """
        Receive an event from the Channels group and push it to the client.
        """
        await self.send_json({
            "event_type": event["event_type"],
            "payload": event["payload"],
        })

    def _get_token_from_query_string(self):
        """
        Extract JWT token from WebSocket query string.
        """
        query_string = self.scope.get("query_string", b"").decode()

        for parameter in query_string.split("&"):
            if "=" not in parameter:
                continue

            key, value = parameter.split("=", 1)

            if key == "token":
                return value

        return None

    @staticmethod
    def _get_user_group(user):
        """
        Resolve the Channels group based on the user's role.
        """
        if user.role == User.Role.DRIVER:
            return driver_group(user.id)

        if user.role == User.Role.PASSENGER:
            return passenger_group(user.id)

        if user.role == User.Role.ADMIN:
            return ADMIN_SAFETY_GROUP

        return None