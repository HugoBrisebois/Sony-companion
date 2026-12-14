import asyncio
import threading
from collections.abc import Callable

from dbus_next import BusType, Message, MessageType, Variant
from dbus_next.aio import MessageBus

BLUEZ = "org.bluez"
ADAPTER_PATH = "/org/bluez/hci0"
ADAPTER_IFACE = "org.bluez.Adapter1"
MEDIA_IFACE = "org.bluez.MediaTransport1"
PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"
OBJECT_MANAGER_IFACE = "org.freedesktop.DBus.ObjectManager"


async def set_adapter_property(properties, name: str, signature: str, value) -> None:
    await properties.call_set(
        ADAPTER_IFACE,
        name,
        Variant(signature, value),
    )

async def enable_pairing_window(seconds: int = 120) -> None:
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    try:
        introspection = await bus.introspect(BLUEZ, ADAPTER_PATH)
        proxy = bus.get_proxy_object(BLUEZ, ADAPTER_PATH, introspection)
        properties = proxy.get_interface("org.freedesktop.DBus.Properties")

        await set_adapter_property(properties, "Powered", "b", True)
        await set_adapter_property(properties, "PairableTimeout", "u", seconds)
        await set_adapter_property(properties, "DiscoverableTimeout", "u", seconds)
        await set_adapter_property(properties, "Pairable", "b", True)
        await set_adapter_property(properties, "Discoverable", "b", True)
    finally:
        bus.disconnect()


class BluetoothAudioMonitor:
    def __init__(
        self,
        on_change: Callable[[bool], None],
        on_error: Callable[[str], None] | None = None,
    ):
        self.on_change = on_change
        self.on_error = on_error or (lambda _error: None)
        self.states: dict[str, str | None] = {}
        self.last_active: bool | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._async_stop_event: asyncio.Event | None = None
        self._stop_requested = threading.Event()
        self._initializing = False
        self._pending_messages: list[Message] = []

    def run(self) -> None:
        try:
            asyncio.run(self._run())
        except Exception as exc:
            if not self._stop_requested.is_set():
                self.on_error(f"BlueZ audio monitor failed: {exc}")
        finally:
            self._loop = None
            self._async_stop_event = None

    async def _run(self) -> None:
        self._loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()
        self._async_stop_event = stop_event
        if self._stop_requested.is_set():
            stop_event.set()

        bus = None
        handler = self._handle_message
        self._initializing = True

        try:
            if self._stop_requested.is_set():
                return

            bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            bus.add_message_handler(handler)
            await self._add_match(
                bus,
                "type='signal',sender='org.bluez',"
                "interface='org.freedesktop.DBus.Properties',"
                "member='PropertiesChanged'",
            )
            await self._add_match(
                bus,
                "type='signal',sender='org.bluez',"
                "interface='org.freedesktop.DBus.ObjectManager',"
                "member='InterfacesAdded'",
            )
            await self._add_match(
                bus,
                "type='signal',sender='org.bluez',"
                "interface='org.freedesktop.DBus.ObjectManager',"
                "member='InterfacesRemoved'",
            )

            introspection = await bus.introspect(BLUEZ, "/")
            proxy = bus.get_proxy_object(BLUEZ, "/", introspection)
            manager = proxy.get_interface(OBJECT_MANAGER_IFACE)
            objects = await manager.call_get_managed_objects()
            for path, interfaces in objects.items():
                if MEDIA_IFACE in interfaces:
                    self._record_transport(
                        path,
                        interfaces[MEDIA_IFACE],
                        publish=False,
                    )

            pending_messages = self._pending_messages
            self._pending_messages = []
            self._initializing = False
            for message in pending_messages:
                self._process_message(message)

            self._publish()
            await stop_event.wait()
        finally:
            self._initializing = False
            self._pending_messages.clear()
            if bus is not None:
                bus.remove_message_handler(handler)
                bus.disconnect()

    async def _add_match(self, bus, rule: str) -> None:
        reply = await bus.call(
            Message(
                destination="org.freedesktop.DBus",
                path="/org/freedesktop/DBus",
                interface="org.freedesktop.DBus",
                member="AddMatch",
                signature="s",
                body=[rule],
            )
        )
        if reply.message_type == MessageType.ERROR:
            detail = reply.body[0] if reply.body else reply.error_name
            raise RuntimeError(f"Could not subscribe to BlueZ signals: {detail}")

    def _handle_message(self, message) -> bool:
        if message.message_type != MessageType.SIGNAL:
            return False

        if not (
            (
                message.interface == PROPERTIES_IFACE
                and message.member == "PropertiesChanged"
            )
            or (
                message.interface == OBJECT_MANAGER_IFACE
                and message.member in ("InterfacesAdded", "InterfacesRemoved")
            )
        ):
            return False

        if self._initializing:
            self._pending_messages.append(message)
            return False

        self._process_message(message)
        return False

    def _process_message(self, message: Message) -> None:
        if (
            message.interface == PROPERTIES_IFACE
            and message.member == "PropertiesChanged"
        ):
            interface, changed, invalidated = message.body
            if interface == MEDIA_IFACE:
                if "State" in changed:
                    self.states[message.path] = changed["State"].value
                elif "State" in invalidated:
                    self.states[message.path] = None
                self._publish()

        elif (
            message.interface == OBJECT_MANAGER_IFACE
            and message.member == "InterfacesAdded"
        ):
            path, interfaces = message.body
            if MEDIA_IFACE in interfaces:
                self._record_transport(path, interfaces[MEDIA_IFACE], publish=False)
                self._publish()

        elif (
            message.interface == OBJECT_MANAGER_IFACE
            and message.member == "InterfacesRemoved"
        ):
            path, interfaces = message.body
            if MEDIA_IFACE in interfaces:
                self.states.pop(path, None)
                self._publish()

    def _record_transport(self, path, properties, publish=True) -> None:
        state = properties.get("State") if properties else None
        self.states[path] = state.value if state is not None else None
        if publish:
            self._publish()

    def _publish(self) -> None:
        active = any(state == "active" for state in self.states.values())
        if active != self.last_active:
            self.last_active = active
            self.on_change(active)

    def stop(self) -> None:
        self._stop_requested.set()
        loop = self._loop
        stop_event = self._async_stop_event
        if loop is not None and stop_event is not None and loop.is_running():
            loop.call_soon_threadsafe(stop_event.set)



if __name__ == "__main__":
    asyncio.run(enable_pairing_window())
    print("Pi is discoverable; select it in your phone's Bluetooth settings")