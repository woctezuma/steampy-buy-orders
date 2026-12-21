from unittest.mock import Mock, patch

import pytest
from steampy.exceptions import ApiException
from steampy.models import Currency, GameOptions

from src.order_utils import cancel_buy_orders, set_buy_orders


class TestCancelBuyOrders:
    def test_keeps_excluded_names_and_other_prices(self) -> None:
        steam_client = Mock()
        listings = {
            "buy_orders": {
                "1": {
                    "order_id": "1",
                    "price": "0,11€",
                    "item_name": "Cheeki Breeki (Foil)",
                },
                "2": {
                    "order_id": "2",
                    "price": "0,11€",
                    "item_name": "CardA (Foil)",
                },
                "3": {
                    "order_id": "3",
                    "price": "0,12€",
                    "item_name": "CardB (Foil)",
                },
            },
        }

        with patch("src.order_utils.time.sleep") as mock_sleep:
            cancel_buy_orders(
                steam_client,
                listings,
                names_to_keep=("Cheeki Breeki",),
                dry_run=False,
            )

        steam_client.market.cancel_buy_order.assert_called_once_with("2")
        mock_sleep.assert_called_once_with(1)

    def test_dry_run_only_prints_planned_cancellation(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        steam_client = Mock()
        listings = {
            "buy_orders": {
                "1": {
                    "order_id": "1",
                    "price": "0,11€",
                    "item_name": "CardA (Foil)",
                },
            },
        }

        cancel_buy_orders(steam_client, listings)

        steam_client.market.cancel_buy_order.assert_not_called()
        assert "Would cancel buy order 1 for CardA (Foil)" in capsys.readouterr().out


class TestSetBuyOrders:
    def test_skips_existing_buy_order(self) -> None:
        steam_client = Mock()
        listings = {"buy_orders": {"1": {"item_name": "CardA"}}}

        set_buy_orders(
            steam_client,
            listings,
            {"5": [730]},
            {730: ["730-CardA"]},
            dry_run=False,
        )

        steam_client.market.create_buy_order.assert_not_called()

    def test_removeprefix_preserves_leading_digits_in_card_name(self) -> None:
        steam_client = Mock()
        listings = {"buy_orders": {"1": {"item_name": "730 Card"}}}

        set_buy_orders(
            steam_client,
            listings,
            {"5": [730]},
            {730: ["730-730 Card"]},
            dry_run=False,
        )

        steam_client.market.create_buy_order.assert_not_called()

    def test_ignores_appids_without_matching_cards(self) -> None:
        steam_client = Mock()

        with patch("src.order_utils.time.sleep"):
            set_buy_orders(
                steam_client,
                {"buy_orders": {}},
                {"5": [440, 730]},
                {730: ["730-CardA"]},
                dry_run=False,
            )

        steam_client.market.create_buy_order.assert_called_once_with(
            "730-CardA",
            "5",
            100,
            GameOptions.STEAM,
            Currency.EURO,
        )

    def test_reports_api_error_and_continues(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        steam_client = Mock()
        responses = [
            ApiException("rate limited"),
            {"buy_orderid": "2"},
        ]
        steam_client.market.create_buy_order.side_effect = responses

        with patch("src.order_utils.time.sleep"):
            set_buy_orders(
                steam_client,
                {"buy_orders": {}},
                {"5": [730]},
                {730: ["730-CardA", "730-CardB"]},
                dry_run=False,
            )

        assert steam_client.market.create_buy_order.call_count == len(responses)
        output = capsys.readouterr().out
        assert "Failed to create buy order for 730-CardA: rate limited" in output
        assert "{'buy_orderid': '2'}" in output

    def test_successful_order_prevents_duplicate_creation(self) -> None:
        steam_client = Mock()

        with patch("src.order_utils.time.sleep"):
            set_buy_orders(
                steam_client,
                {"buy_orders": {}},
                {"5": [730], "6": [730]},
                {730: ["730-CardA"]},
                dry_run=False,
            )

        steam_client.market.create_buy_order.assert_called_once()

    def test_same_card_name_for_different_apps_is_not_a_duplicate(self) -> None:
        steam_client = Mock()
        appid_to_cards = {440: ["440-CardA"], 730: ["730-CardA"]}

        with patch("src.order_utils.time.sleep"):
            set_buy_orders(
                steam_client,
                {"buy_orders": {}},
                {"5": [440, 730]},
                appid_to_cards,
                dry_run=False,
            )

        assert steam_client.market.create_buy_order.call_count == len(appid_to_cards)

    def test_dry_run_only_prints_one_planned_order(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        steam_client = Mock()

        set_buy_orders(
            steam_client,
            {"buy_orders": {}},
            {"5": [730], "6": [730]},
            {730: ["730-CardA"]},
        )

        steam_client.market.create_buy_order.assert_not_called()
        output = capsys.readouterr().out
        assert output.count("Would create buy order for 730-CardA") == 1
