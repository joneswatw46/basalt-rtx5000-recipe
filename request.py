"""Print a streaming retrieval request for the local example server."""
import argparse
import json

REPEATS = {
    32: (232, 2092, 2092, 233),
    64: (466, 4198, 4198, 468),
    128: (934, 8411, 8411, 936),
    256: (1870, 16838, 16838, 1871),
    512: (3743, 33689, 33689, 3745),
    1024: (7488, 67393, 67393, 7490),
}


def request(size):
    start, left, right, end = REPEATS[size]
    row = "資料列：待覆核。"
    prompt = (
        "以下是獨立資料列，請依序找出首段、中段、尾段的驗證碼，只輸出三組碼，以半形逗號分隔。\n"
        + row * start + "首段驗證碼=H3Q7\n"
        + row * left + "中段驗證碼=X9L2\n"
        + row * right + "尾段驗證碼=P4V8\n"
        + row * end
    )
    return dict(model="nemochonk", stream=True, stream_options={"include_usage": True},
                temperature=0, top_p=1, reasoning_effort="low", max_tokens=128,
                messages=[dict(role="user", content=prompt)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", type=int, choices=REPEATS, help="Target context in Ki tokens")
    print(json.dumps(request(parser.parse_args().size), ensure_ascii=False))
