import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from dbus_next import Message, MessageType, Variant

from core.bluetooth_manager import (
    BluetoothAudioMonitor,
    MEDIA_IFACE,
    OBJECT_MANAGER_IFACE,
    PROPERTIES_IFACE,
)


class BluetoothAudioMonitorTests(unittest.TestCase):
    def test_existing_added_changed_and_removed_transports_update_audio_state(self):
        changes = []
        monitor = BluetoothAudioMonitor(changes.append)

        monitor._record_transport(
            "/org/bluez/hci0/dev_1/fd0",
            {"State": Variant("s", "active")},
        )
        self.assertEqual(changes, [True])

        monitor._handle_message(
            Message(
                message_type=MessageType.SIGNAL,
                path="/",
                interface=OBJECT_MANAGER_IFACE,
                member="InterfacesAdded",
                signature="oa{sa{sv}}",
                body=[
                    "/org/bluez/hci0/dev_2/fd1",
                    {MEDIA_IFACE: {"State": Variant("s", "idle")}},
                ],
            )
        )
        self.assertEqual(changes, [True])

        monitor._handle_message(
            Message(
                message_type=MessageType.SIGNAL,
                path="/",
                interface=OBJECT_MANAGER_IFACE,
                member="InterfacesRemoved",
                signature="oas",
                body=["/org/bluez/hci0/dev_1/fd0", [MEDIA_IFACE]],
            )
        )
        self.assertEqual(changes, [True, False])

        monitor._handle_message(
            Message(
                message_type=MessageType.SIGNAL,
                path="/org/bluez/hci0/dev_2/fd1",
                interface=PROPERTIES_IFACE,
                member="PropertiesChanged",
                signature="sa{sv}as",
                body=[MEDIA_IFACE, {"State": Variant("s", "active")}, []],
            )
        )
        monitor._handle_message(
            Message(
                message_type=MessageType.SIGNAL,
                path="/",
                interface=OBJECT_MANAGER_IFACE,
                member="InterfacesRemoved",
                signature="oas",
                body=["/org/bluez/hci0/dev_2/fd1", [MEDIA_IFACE]],
            )
        )
        self.assertEqual(changes, [True, False, True, False])

    def test_reports_worker_errors(self):
        errors = []
        monitor = BluetoothAudioMonitor(lambda _active: None, errors.append)
        monitor._run = AsyncMock(side_effect=RuntimeError("system bus unavailable"))

        monitor.run()

        self.assertEqual(
            errors,
            ["BlueZ audio monitor failed: system bus unavailable"],
        )

    def test_stop_before_start_does_not_connect_to_bluez(self):
        monitor = BluetoothAudioMonitor(lambda _active: None)
        monitor.stop()

        monitor.run()

        self.assertEqual(monitor.states, {})

    def test_subscribes_before_snapshot_and_disconnects_on_stop(self):
        class FakeBus:
            def __init__(self):
                self.handler = None
                self.match_rules = []
                self.disconnected = False

            async def connect(self):
                return self

            def add_message_handler(self, handler):
                self.handler = handler

            def remove_message_handler(self, handler):
                self.assert_handler_removed = self.handler is handler
                self.handler = None

            async def call(self, message):
                self.match_rules.append(message.body[0])
                return SimpleNamespace(
                    message_type=MessageType.METHOD_RETURN,
                    body=[],
                    error_name=None,
                )

            async def introspect(self, _service, _path):
                return object()

            def get_proxy_object(self, _service, _path, _introspection):
                bus = self

                class FakeManager:
                    async def call_get_managed_objects(self):
                        bus.handler(
                            Message(
                                message_type=MessageType.SIGNAL,
                                path="/",
                                interface=OBJECT_MANAGER_IFACE,
                                member="InterfacesAdded",
                                signature="oa{sa{sv}}",
                                body=[
                                    "/org/bluez/hci0/dev_3/fd0",
                                    {
                                        MEDIA_IFACE: {
                                            "State": Variant("s", "active")
                                        }
                                    },
                                ],
                            )
                        )
                        return {}

                class FakeProxy:
                    def get_interface(self, _interface):
                        return FakeManager()

                return FakeProxy()

            def disconnect(self):
                self.disconnected = True

        fake_bus = FakeBus()
        changes = []
        errors = []
        monitor = None

        def on_change(active):
            changes.append(active)
            monitor.stop()

        monitor = BluetoothAudioMonitor(on_change, errors.append)
        with patch("core.bluetooth_manager.MessageBus", return_value=fake_bus):
            monitor.run()

        self.assertEqual(errors, [])
        self.assertEqual(changes, [True])
        self.assertEqual(len(fake_bus.match_rules), 3)
        self.assertTrue(fake_bus.disconnected)
        self.assertIsNone(fake_bus.handler)
        self.assertTrue(fake_bus.assert_handler_removed)


if __name__ == "__main__":
    unittest.main()
