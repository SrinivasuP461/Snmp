import webview
import subprocess
import sys
import os
import multiprocessing
import re


# -------------------------
# Resource path (PyInstaller safe)
# -------------------------
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(os.path.dirname(sys.argv[0]))
    return os.path.join(base_path, relative_path)


# -------------------------
# API class
# -------------------------
class Api:

    def snmp_get(self, host, oid, community="public", version="2c", timeout=5):
        try:
            snmpget = resource_path("SnmpGet.exe")

            cmd = [
                snmpget,
                f"-r:{host}",
                f"-v:{version}",
                f"-c:{community}",
                f"-t:{timeout}",
                f"-o:{oid}",
                "-q"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            if result.returncode != 0:
                return {
                    "success": False,
                    "error": result.stderr.strip() or "SNMP GET failed"
                }

            return {
                "success": True,
                "value": result.stdout.strip()
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def snmp_set(self, host, oid, value, vtype="str", community="private", version="2c", timeout=5):
        try:
            snmpset = resource_path("SnmpSet.exe")

            cmd = [
                snmpset,
                f"-r:{host}",
                f"-v:{version}",
                f"-c:{community}",
                f"-t:{timeout}",
                f"-o:{oid}",
                f"-val:{value}",
                f"-tp:{vtype}",
                "-q"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            if result.returncode != 0:
                return {
                    "success": False,
                    "error": result.stderr.strip() or "SNMP SET failed"
                }

            return {
                "success": True,
                "message": "SNMP SET successful"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def snmp_get_bulk(self, host, oids, community="public", version="2c", timeout=5):
        results = {}
        for oid in oids:
            r = self.snmp_get(host, oid, community, version, timeout)
            results[oid] = r["value"] if r["success"] else f"Error: {r['error']}"
        return results

     # -------------------------
    # List network interfaces
    # -------------------------
    def get_interfaces(self):
        try:
            cmd = "netsh interface show interface"
            r = subprocess.run(cmd, capture_output=True, text=True, shell=True)

            interfaces = []
            for line in r.stdout.splitlines():
                line = line.strip()
                if line and not line.startswith("Admin") and "Connected" in line:
                    # Interface name is the last column
                    interfaces.append(line.split()[-1])

            return interfaces

        except Exception as e:
            return []


    # -------------------------
    # Get current network info
    # -------------------------
    def get_network_info(self, interface_name):
        try:
            cmd = f'netsh interface ip show address name="{interface_name}"'
            r = subprocess.run(cmd, capture_output=True, text=True, shell=True)

            if r.returncode != 0:
                return {"success": False, "error": r.stderr.strip()}

            ip = subnet = gateway = ""

            for line in r.stdout.splitlines():
                line = line.strip()

                if line.startswith("IP Address"):
                    ip = line.split(":")[1].strip()

                elif line.startswith("Subnet Prefix"):
                    prefix = int(line.split("/")[-1].split()[0])
                    mask = (0xffffffff << (32 - prefix)) & 0xffffffff
                    subnet = ".".join(str((mask >> i) & 255) for i in (24, 16, 8, 0))

                elif line.startswith("Default Gateway"):
                    gateway = line.split(":")[1].strip()

            if not ip:
                return {"success": False, "error": "No IP assigned"}

            return {
                "success": True,
                "ip": ip,
                "subnet": subnet,
                "gateway": gateway
            }

        except Exception as e:
            return {"success": False, "error": str(e)}


    # -------------------------
    # Set network settings
    # -------------------------
    def set_network_settings(self, interface_name, ip, subnet, gateway, trap_id):
        try:
            cmd = (
                f'netsh interface ip set address '
                f'name="{interface_name}" static {ip} {subnet} {gateway}'
            )

            r = subprocess.run(cmd, capture_output=True, text=True, shell=True)

            if r.returncode != 0:
                return {"success": False, "error": r.stderr.strip()}

            # Save Trap ID safely (APPDATA)
            base = os.getenv("APPDATA")
            app_dir = os.path.join(base, "MyNetworkApp")
            os.makedirs(app_dir, exist_ok=True)

            with open(os.path.join(app_dir, "trap_id.txt"), "w") as f:
                f.write(trap_id)

            return {
                "success": True,
                "message": "Network settings applied successfully."
            }

        except Exception as e:
            return {"success": False, "error": str(e)}


# -------------------------
# Main entry point
# -------------------------
def main():
    if not os.path.exists(resource_path("SnmpGet.exe")):
        raise FileNotFoundError("SnmpGet.exe not found")

    if not os.path.exists(resource_path("SnmpSet.exe")):
        raise FileNotFoundError("SnmpSet.exe not found")

    api = Api()
    gui_path = resource_path("index.html")

    webview.create_window(
        title="SNMP Tool",
        url=gui_path,
        js_api=api,
        width=1000,
        height=700
    )

    webview.start(debug=False)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
