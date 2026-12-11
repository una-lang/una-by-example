"""Calls the Una covenant check over HTTP and JSON. Standard library only."""
import http.client, json, sys, urllib.error, urllib.request

# No proxy: the figures go to the component and nowhere else, whatever the environment says.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))

class Refused(Exception):
    """The Una side refused the input at its boundary (HTTP 400)."""

def check(base_url, net_assets_cents, subordinated_cents):
    """Returns ("meets_floor", headroom) or ("below_floor", shortfall), all in cents."""
    body = json.dumps({"net_assets_cents": net_assets_cents,
                       "subordinated_cents": subordinated_cents}).encode()
    request = urllib.request.Request(base_url + "/covenant", data=body, method="POST",
                                     headers={"content-type": "application/json"})
    try:
        with DIRECT.open(request, timeout=5) as reply:
            status, answer = reply.status, json.load(reply)
    except urllib.error.HTTPError as error:  # 4xx and 5xx arrive here
        status, raw = error.code, error.read()
        if status not in (400, 422):
            raise RuntimeError(f"the component answered {status} {raw!r}")
        answer = json.loads(raw)
    if status == 400:
        raise Refused(answer["error"])
    if status == 200 and answer["verdict"] == "meets_floor":
        return "meets_floor", answer["headroom_cents"]
    if status == 422 and answer["verdict"] == "below_floor":
        return "below_floor", answer["shortfall_cents"]
    raise RuntimeError(f"unexpected reply {status} {answer!r}")

def main(base_url):
    cases = [(9_600_000_000, 1_600_000_000), (9_600_000_000, 1_728_000_000),
             (9_600_000_000, 1_727_999_999), (0, 0), (100, 101), (100.5, 20)]
    for net, subordinated in cases:
        try:
            verdict, cents = check(base_url, net, subordinated)
            print(f"{net} {subordinated}: {verdict}, {cents} cents")
        except Refused as reason:
            print(f"{net} {subordinated}: refused at the boundary: {reason}")
        except (RuntimeError, OSError, ValueError, KeyError, TypeError,
                http.client.HTTPException) as failure:
            print(f"{net} {subordinated}: the call failed: {failure}")
            return 1
    return 0

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -I client.py BASE_URL, such as http://127.0.0.1:8090")
    sys.exit(main(sys.argv[1].rstrip("/")))
