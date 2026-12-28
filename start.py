import json
import os
import logging
import html
import requests

from search import search

STATE_FILE = "items.json"
PUSHPLUS_URL = "https://www.pushplus.plus/send"


def load_settings():
    with open("settings.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_state():
    if not os.path.exists(STATE_FILE):
        return None
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def send_push(token, item, old_price=None):
    title = "煤炉新品提醒" if old_price is None else "煤炉商品降价提醒"

    content = (
        f"<b>{html.escape(item.productName)}</b><br>"
        f"价格：{old_price + ' → ' if old_price is not None else ''}"
        f"{item.price} 日元<br>"
        f'<a href="{html.escape(item.productURL, quote=True)}">查看商品</a>'
    )

    response = requests.post(
        PUSHPLUS_URL,
        json={
            "token": token,
            "title": title,
            "content": content,
            "template": "html"
        },
        timeout=20
    )
    response.raise_for_status()

    result = response.json()
    if str(result.get("code")) != "200":
        raise RuntimeError(f"PushPlus 返回错误：{result}")


def main():
    logging.basicConfig(level=logging.INFO)

    token = os.environ.get("PUSHPLUS_TOKEN")
    if not token:
        raise RuntimeError("没有找到 PUSHPLUS_TOKEN")

    args = load_settings()
    old_state = load_state()

    current_items = search(
        args["keywords"][0],
        {
            "proxies": args.get("proxies") or None,
            "mercari_settings": args["mercari_settings"]
        },
        sites=["mercari"],
        maximum_page=1
    )

    if not current_items:
        raise RuntimeError("搜索结果为空，暂不更新商品记录")

    current_state = {}
    for item in current_items:
        current_state[item.id] = {
            "name": item.productName,
            "price": str(item.price),
            "url": item.productURL
        }

    if old_state is None:
        save_state(current_state)
        logging.info("首次运行：已建立商品基线，不发送历史商品通知。")
        return

    for item in current_items:
        old = old_state.get(item.id)

        if old is None:
            send_push(token, item)
            logging.info(f"发现新品：{item.productName}")

        elif int(item.price) < int(old["price"]):
            send_push(token, item, old["price"])
            logging.info(f"发现降价：{item.productName}")

    old_state.update(current_state)
    save_state(old_state)
    logging.info("本次检查完成。")


if __name__ == "__main__":
    main()
