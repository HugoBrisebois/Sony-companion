import asyncio

from dbus_next import BusType, Variant
from dbus_next.aio import MessageBus

BLUEZ = "org.bluez"
ADAPTER_PATH = "/org/bluez/hci0"
ADAPTER_IFACE = "org.bluez.Adapter1"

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

def on_properties_changed(self, interface_name, changed, invalidated):
    if interface_name != "org.bluez.MediaTransport1":
        return

    state = changed.get("State")
    if state is not None:
        self.on_audio_state(state.value == "active")



if __name__ == "__main__":
    asyncio.run(enable_pairing_window())
    print("Pi is discouverable; select it in your phone's bluetooth or what ever other devices' settings")