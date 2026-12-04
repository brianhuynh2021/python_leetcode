import os
from urllib.error import URLError
from urllib.request import urlopen


def main():
    url = os.environ.get("SERVICE_B_URL", "http://service-b:8000/detect")

    print("Step 1: Send request")
    try:
        with urlopen(url, timeout=5) as response:
            response.read()
    except (URLError, TimeoutError) as exc:
        print(f"Request failed: {exc}")
        return 1

    print("Step 2: Receive response")
    print("Step 3: Continue processing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
