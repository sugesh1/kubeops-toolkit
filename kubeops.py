#!/usr/bin/env python3

"""
KubeOps Toolkit
Open-source Kubernetes health diagnostics.
"""

import subprocess
import json
import sys


def get_pods():
    result = subprocess.run(
        ["kubectl", "get", "pods", "-A", "-o", "json"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30
    )
    return json.loads(result.stdout)["items"]


def check_pods(pods):
    issues = 0

    print("\n=== KubeOps Health Report ===\n")

    for pod in pods:
        name = pod["metadata"]["name"]
        namespace = pod["metadata"]["namespace"]
        status = pod.get("status", {})
        phase = status.get("phase", "Unknown")

        if phase == "Succeeded":
            continue

        containers = status.get("containerStatuses", [])

        restarts = sum(
            container.get("restartCount", 0)
            for container in containers
        )

        ready = bool(containers) and all(
            container.get("ready", False)
            for container in containers
        )

        if phase != "Running" or not ready or restarts > 5:
            issues += 1

            print(f"[WARNING] {namespace}/{name}")
            print(f"  Status: {phase}")
            print(f"  Ready: {ready}")
            print(f"  Restarts: {restarts}\n")

    print(f"Total pods inspected: {len(pods)}")
    print(f"Potential issues detected: {issues}")

    if issues == 0:
        print("No pod health issues detected.")

    return issues


def main():
    try:
        pods = get_pods()
        issues = check_pods(pods)
        return 1 if issues else 0

    except FileNotFoundError:
        print("Error: kubectl is not installed.", file=sys.stderr)

    except subprocess.CalledProcessError as error:
        print(f"Kubernetes error: {error.stderr}", file=sys.stderr)

    except subprocess.TimeoutExpired:
        print("Error: Kubernetes request timed out.", file=sys.stderr)

    except (ValueError, KeyError) as error:
        print(f"Invalid Kubernetes response: {error}", file=sys.stderr)

    return 2


if __name__ == "__main__":
    sys.exit(main())
