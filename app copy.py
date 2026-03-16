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
    # Get Current Network Info
    # -------------------------
    def get_network_info(self, interface_name):
        try:
            result = subprocess.run("ipconfig", capture_output=True, text=True, shell=True)
            if result.returncode != 0:
                return {"success": False, "error": "Failed to run ipconfig"}

            output = result.stdout

            # Regex to find IP, Subnet, Gateway
            pattern = rf"{re.escape(interface_name)}.*?IPv4 Address.*?:\s*([\d.]+).*?Subnet Mask.*?:\s*([\d.]+).*?Default Gateway.*?:\s*([\d.]+)"
            match = re.search(pattern, output, re.DOTALL | re.IGNORECASE)

            if match:
                ip, subnet, gateway = match.groups()
                return {"success": True, "ip": ip, "subnet": subnet, "gateway": gateway}
            else:
                return {"success": False, "error": "Interface not found or disconnected"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    # -------------------------
    # Set Network Settings (fixed)
    # -------------------------
    def set_network_settings(self, interface_name, ip, subnet, gateway, trap_id):
        try:
            # Build command as a single string (works with shell=True)
            cmd = f'netsh interface ip set address name="{interface_name}" static {ip} {subnet} {gateway}'
            result = subprocess.run(cmd, capture_output=True, text=True, shell=True)

            if result.returncode != 0:
                return {"success": False, "error": result.stderr.strip() or "Failed to set network settings"}

            # Save trap_id to file
            with open("trap_id.txt", "w") as f:
                f.write(trap_id)

            return {"success": True, "message": f"Network settings applied and Trap ID {trap_id} saved."}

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
