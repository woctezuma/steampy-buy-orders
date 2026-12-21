import time

from steampy.client import SteamClient
from steampy.exceptions import ApiException
from steampy.models import Currency, GameOptions

COOLDOWN_IN_SECONDS: int = 1


def cancel_buy_orders(
    steam_client: SteamClient,
    listings: dict,
    price_of_interest: str = "0,11€",
    names_to_keep: tuple = (),
    dry_run: bool = True,
) -> None:
    for e in listings["buy_orders"].values():
        if e["price"] == price_of_interest:
            if any(s in e["item_name"] for s in names_to_keep):
                continue
            action = "Would cancel" if dry_run else "Cancelling"
            print(f"{action} buy order {e['order_id']} for {e['item_name']}")
            if dry_run:
                continue
            steam_client.market.cancel_buy_order(e["order_id"])
            time.sleep(COOLDOWN_IN_SECONDS)


def set_buy_orders(
    steam_client: SteamClient,
    listings: dict,
    price_to_appids: dict[str, list[int]],
    appid_to_cards: dict[int, list[str]],
    quantity: int = 100,
    dry_run: bool = True,
) -> None:
    card_names_with_existing_buy_orders = {
        e["item_name"] for e in listings["buy_orders"].values()
    }
    created_market_names: set[str] = set()

    for price_single_item, app_ids in price_to_appids.items():
        # Set {quantity} buy orders at {price_single_item} for every foil card for every appID in the list price_to_appids[price_single_item]

        for app_id in sorted(app_ids):
            print(f"AppID: {app_id}")
            for market_name in appid_to_cards.get(app_id, []):
                print(f"- {market_name}")

                card_name = market_name.removeprefix(f"{app_id}-")
                if (
                    card_name in card_names_with_existing_buy_orders
                    or market_name in created_market_names
                ):
                    continue

                if dry_run:
                    print(
                        f"Would create buy order for {market_name} "
                        f"at {price_single_item} (quantity: {quantity})",
                    )
                    created_market_names.add(market_name)
                    continue

                try:
                    response = steam_client.market.create_buy_order(
                        market_name,
                        price_single_item,
                        quantity,
                        GameOptions.STEAM,
                        Currency.EURO,
                    )
                except ApiException as exc:
                    print(f"Failed to create buy order for {market_name}: {exc}")
                else:
                    print(response)
                    created_market_names.add(market_name)
                time.sleep(COOLDOWN_IN_SECONDS)
