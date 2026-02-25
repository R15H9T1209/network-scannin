#!/usr/bin/env python3
"""
Authorized Network Inventory Tool
- Checks host reachability (ICMP ping via system call)
- Attempts TCP connect to specified ports
- Logs results to CSV

For use ONLY on systems/networks you own or have explicit permission to test.
"""

import subprocess
import socket
import csv
import platform
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ====== CONFIG ======
TARGETS = ["192.168.1.1", "192.168.1.10"]  # Replace with authorized lab IPs
PORTS = [22, 80, 443]                     # Keep minimal and authorized
TIMEOUT = 1.5
MAX_WORKERS = 50
OUTPUT_FILE = "network_inventory_results.csv"
# ====================


def ping_host(host):
    """Return True if host responds to a single ping."""
    param = "-n" if platform.system().lower() == "windows" else "-c"
    command = ["ping", param, "1", host]
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3
        )
        return result.returncode == 0
    except Exception:
        return False


def check_port(host, port):
    """Attempt TCP connection to host:port."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(TIMEOUT)
            result = sock.connect_ex((host, port))
            return result == 0
    except Exception:
        return False


def scan_host(host):
    """Scan a single host."""
    results = {
        "host": host,
        "reachable": False,
        "open_ports": []
    }

    if ping_host(host):
        results["reachable"] = True
        for port in PORTS:
            if check_port(host, port):
                results["open_ports"].append(port)

    return results


def main():
    print("Starting authorized network inventory...")
    start_time = datetime.now()

    all_results = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(scan_host, host): host for host in TARGETS}
        for future in as_completed(futures):
            result = future.result()
            print(f"Scanned {result['host']} - Reachable: {result['reachable']} - Open Ports: {result['open_ports']}")
            all_results.append(result)

    with open(OUTPUT_FILE, mode="w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Host", "Reachable", "Open Ports"])
        for r in all_results:
            writer.writerow([
                r["host"],
                r["reachable"],
                ",".join(map(str, r["open_ports"]))
            ])

    print(f"\nScan complete. Results saved to {OUTPUT_FILE}")
    print(f"Duration: {datetime.now() - start_time}")


if __name__ == "__main__":
    main()