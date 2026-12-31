import unittest

from arabic_address_parser import address_key, format_address, normalize_for_match, parse_address


class StreetTest(unittest.TestCase):
    def test_street_with_number(self):
        result = parse_address("شارع ٩، المعادي، القاهرة")
        self.assertEqual(result["street"], "شارع 9")
        self.assertEqual(result["street_number"], "9")

    def test_street_without_number(self):
        result = parse_address("شارع التسعين الشمالي، القاهرة الجديدة")
        self.assertEqual(result["street"], "شارع التسعين الشمالي")
        self.assertIsNone(result["street_number"])

    def test_leading_number_before_street(self):
        result = parse_address("١٥ شارع الجيزة، الدقي، الجيزة")
        self.assertEqual(result["street"], "15 شارع الجيزة")
        self.assertEqual(result["street_number"], "15")

    def test_street_shorthand(self):
        result = parse_address("ش ٩، المعادي، القاهرة")
        self.assertEqual(result["street"], "ش 9")

    def test_road_word(self):
        result = parse_address("طريق الأوتوستراد، المعادي، القاهرة")
        self.assertEqual(result["street"], "طريق الأوتوستراد")


class BuildingTest(unittest.TestCase):
    def test_villa(self):
        result = parse_address("فيلا ١٢، التجمع الخامس، القاهرة الجديدة")
        self.assertEqual(result["building"], "فيلا 12")
        self.assertEqual(result["building_number"], "12")

    def test_building(self):
        result = parse_address("مبنى ٤٥، شارع الملك فهد، الرياض")
        self.assertEqual(result["building"], "مبنى 45")
        self.assertEqual(result["building_number"], "45")

    def test_tower(self):
        result = parse_address("برج النيل، الدقي، الجيزة")
        self.assertEqual(result["building"], "برج النيل")
        self.assertIsNone(result["building_number"])


class FloorApartmentTest(unittest.TestCase):
    def test_floor_digits(self):
        self.assertEqual(parse_address("شارع ٩، القاهرة، الدور ٣")["floor"], "3")

    def test_floor_ordinal(self):
        self.assertEqual(parse_address("شارع ٩، القاهرة، الدور الثاني")["floor"], "2")

    def test_floor_ground(self):
        self.assertEqual(parse_address("شارع ٩، القاهرة، الدور الأرضي")["floor"], "0")

    def test_apartment(self):
        self.assertEqual(parse_address("شارع ٩، القاهرة، شقة ٥")["apartment"], "5")

    def test_apartment_unit_word(self):
        self.assertEqual(parse_address("شارع ٩، القاهرة، وحدة ١٢")["apartment"], "12")

    def test_full_egyptian_address(self):
        result = parse_address("شارع ٩، المعادي، القاهرة، الدور ٣، شقة ٥")
        self.assertEqual(result["floor"], "3")
        self.assertEqual(result["apartment"], "5")
        self.assertEqual(result["district"], "المعادي")
        self.assertEqual(result["city"], "القاهرة")


class CityGovernorateTest(unittest.TestCase):
    def test_city_to_governorate(self):
        result = parse_address("شارع التسعين، القاهرة الجديدة")
        self.assertEqual(result["city"], "القاهرة الجديدة")
        self.assertEqual(result["governorate"], "القاهرة")
        self.assertEqual(result["country"], "EG")

    def test_saudi_city(self):
        result = parse_address("شارع الملك فهد، الرياض")
        self.assertEqual(result["city"], "الرياض")
        self.assertEqual(result["country"], "SA")
        self.assertEqual(result["country_name"], "السعودية")

    def test_uae_city(self):
        result = parse_address("شارع ٢٦، دبي")
        self.assertEqual(result["city"], "دبي")
        self.assertEqual(result["country"], "AE")

    def test_known_district_gives_city(self):
        result = parse_address("شارع ٩، المعادي")
        self.assertEqual(result["city"], "القاهرة")
        self.assertIn("city", result["inferred"])

    def test_district_keyword(self):
        result = parse_address("مبنى ٤٥، شارع الملك فهد، حي العليا، الرياض")
        self.assertEqual(result["district"], "حي العليا")
        self.assertEqual(result["city"], "الرياض")

    def test_second_city_becomes_governorate(self):
        result = parse_address("شارع ٩، القاهرة، الجيزة")
        self.assertEqual(result["city"], "القاهرة")
        self.assertEqual(result["governorate"], "الجيزة")

    def test_governorate_inferred_flag(self):
        result = parse_address("شارع التسعين، القاهرة الجديدة")
        self.assertIn("governorate", result["inferred"])


class PostalTest(unittest.TestCase):
    def test_postal_with_city(self):
        result = parse_address("مبنى ٤٥، شارع الملك فهد، الرياض ١٢٢١١")
        self.assertEqual(result["city"], "الرياض")
        self.assertEqual(result["postal_code"], "12211")

    def test_postal_alone(self):
        result = parse_address("شارع الملك فهد، الرياض، ١٢٢١١")
        self.assertEqual(result["postal_code"], "12211")


class SeparatorTest(unittest.TestCase):
    def test_dash_separated(self):
        result = parse_address("مبنى ٤٥ - شارع الملك فهد - حي العليا - الرياض")
        self.assertEqual(result["street"], "شارع الملك فهد")
        self.assertEqual(result["building"], "مبنى 45")

    def test_newlines(self):
        result = parse_address("مبنى ٤٥\nشارع الملك فهد\nالرياض")
        self.assertEqual(result["street"], "شارع الملك فهد")
        self.assertEqual(result["city"], "الرياض")

    def test_unknown_segment_kept(self):
        result = parse_address("شارع ٩، المعادي، القاهرة، أمام مسجد النور")
        self.assertIn("أمام مسجد النور", result["extra"])

    def test_extra_before_city_becomes_district(self):
        result = parse_address("شارع ٩، زهراء المعادي، القاهرة")
        self.assertEqual(result["district"], "زهراء المعادي")
        self.assertIn("district", result["inferred"])


class KeyTest(unittest.TestCase):
    def test_key_stable_across_spellings(self):
        first = parse_address("شارع ٩، المعادي، القاهرة، شقة ٥")
        second = parse_address("شارع 9 ، المعادى ، القاهره ، شقه 5")
        self.assertEqual(first["key"], second["key"])

    def test_key_differs_by_apartment(self):
        first = parse_address("شارع ٩، المعادي، القاهرة، شقة ٥")
        second = parse_address("شارع ٩، المعادي، القاهرة، شقة ٦")
        self.assertNotEqual(first["key"], second["key"])

    def test_key_starts_with_country(self):
        self.assertTrue(parse_address("شارع ٩، القاهرة")["key"].startswith("eg|"))

    def test_address_key_function(self):
        self.assertEqual(address_key({"country": "EG", "city": "القاهرة", "floor": 3}),
                         "eg|القاهره|f3")


class OutputTest(unittest.TestCase):
    def test_digits_are_ascii(self):
        result = parse_address("شارع ٩، الدور ٣، شقة ٥، المعادي، القاهرة")
        self.assertEqual(result["street"], "شارع 9")
        self.assertEqual(result["floor"], "3")

    def test_raw_kept(self):
        result = parse_address("شارع ٩، المعادي، القاهرة")
        self.assertEqual(result["raw"], "شارع ٩، المعادي، القاهرة")

    def test_empty_address(self):
        result = parse_address("")
        self.assertIsNone(result["street"])
        self.assertIsNone(result["city"])
        self.assertEqual(result["missing"], ["street", "city"])

    def test_missing_only_city(self):
        self.assertEqual(parse_address("شارع ٩")["missing"], ["city"])

    def test_format_address(self):
        result = parse_address("شارع ٩، المعادي، القاهرة، الدور ٣، شقة ٥")
        self.assertEqual(format_address(result), "شارع 9، المعادي، القاهرة، الدور 3، شقة 5")

    def test_format_no_duplicate_governorate(self):
        result = parse_address("شارع ٩، القاهرة")
        self.assertEqual(format_address(result), "شارع 9، القاهرة")

    def test_normalize_for_match(self):
        self.assertEqual(normalize_for_match("إسماعيلية"), normalize_for_match("اسماعيليه"))


if __name__ == "__main__":
    unittest.main()
