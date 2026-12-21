import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils import clean_price_to_appids, get_appid_to_cards, get_target_appids


class TestGetTargetAppids:
    def test_single_price(self) -> None:
        price_to_appids = {"5": [730, 440]}
        result = get_target_appids(price_to_appids)
        assert result == [440, 730]

    def test_multiple_prices_with_overlap(self) -> None:
        price_to_appids = {"5": [730, 440], "6": [440, 570]}
        result = get_target_appids(price_to_appids)
        assert result == [440, 570, 730]

    def test_empty_input(self) -> None:
        result = get_target_appids({})
        assert result == []


class TestGetAppidToCards:
    def test_filters_by_target_appids(self) -> None:
        foil_cards = ["730-CardA", "440-CardB", "570-CardC"]
        target_appids = [730, 440]
        result = get_appid_to_cards(foil_cards, target_appids)
        assert result == {730: ["730-CardA"], 440: ["440-CardB"]}

    def test_multiple_cards_same_appid(self) -> None:
        foil_cards = ["730-CardA", "730-CardB", "440-CardC"]
        target_appids = [730]
        result = get_appid_to_cards(foil_cards, target_appids)
        assert result == {730: ["730-CardA", "730-CardB"]}

    def test_no_matches(self) -> None:
        foil_cards = ["730-CardA"]
        target_appids = [440]
        result = get_appid_to_cards(foil_cards, target_appids)
        assert result == {}

    def test_empty_foil_cards(self) -> None:
        result = get_appid_to_cards([], [730])
        assert result == {}


class TestCleanPriceToAppids:
    def test_removes_skipped_appids(self) -> None:
        price_to_appids = {"5": [730, 440, 570]}
        to_skip = {"5": [440]}
        result = clean_price_to_appids(price_to_appids, to_skip)
        assert result == {"5": [570, 730]}

    def test_no_skip_entry_for_price(self) -> None:
        price_to_appids = {"5": [730, 440]}
        to_skip = {"6": [440]}
        result = clean_price_to_appids(price_to_appids, to_skip)
        assert result == {"5": [440, 730]}

    def test_empty_to_skip(self) -> None:
        price_to_appids = {"5": [730, 440]}
        result = clean_price_to_appids(price_to_appids, {})
        assert result == {"5": [440, 730]}

    def test_skip_all_appids(self) -> None:
        price_to_appids = {"5": [730, 440]}
        to_skip = {"5": [730, 440]}
        result = clean_price_to_appids(price_to_appids, to_skip)
        assert result == {"5": []}

    def test_skip_appids_not_in_list(self) -> None:
        price_to_appids = {"5": [730, 440]}
        to_skip = {"5": [999]}
        result = clean_price_to_appids(price_to_appids, to_skip)
        assert result == {"5": [440, 730]}

    def test_does_not_mutate_inputs(self) -> None:
        price_to_appids = {"5": [730, 440, 570]}
        to_skip = {"5": [440]}

        result = clean_price_to_appids(price_to_appids, to_skip)

        assert result == {"5": [570, 730]}
        assert result is not price_to_appids
        assert price_to_appids == {"5": [730, 440, 570]}
        assert to_skip == {"5": [440]}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
