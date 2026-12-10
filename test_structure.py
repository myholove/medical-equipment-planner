"""Проверки классов и модулей; технические фикстуры, не реальная апробация."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import unittest
from models import Offer, Need, PlanLine, PlanResult
from planning import EquipmentPlanner, parse_needs
from planner import build_plan
from test_planner import row


class StructureTests(unittest.TestCase):
    def test_parser_returns_domain_objects(self):
        need = parse_needs([row()])[0]
        self.assertIsInstance(need, Need)
        self.assertEqual(need.offers, (Offer('M', 110, True),))

    def test_need_deficit_cannot_be_negative(self):
        self.assertEqual(Need('A', 1, 5, 1, (Offer('M', 100, True),)).deficit, 0)

    def test_model_is_immutable(self):
        offer = Offer('M', 100, True)
        with self.assertRaises(FrozenInstanceError):
            offer.price = 200

    def test_offer_rejects_zero_price(self):
        with self.assertRaises(ValueError):
            Offer('M', 0, True)

    def test_offer_rejects_bool_price(self):
        with self.assertRaises(ValueError):
            Offer('M', True, True)

    def test_need_rejects_zero_priority(self):
        with self.assertRaises(ValueError):
            Need('A', 1, 0, 0, (Offer('M', 1, True),))

    def test_need_rejects_mutable_offers(self):
        with self.assertRaises(ValueError):
            Need('A', 1, 0, 1, [Offer('M', 1, True)])

    def test_line_rejects_excess_quantity(self):
        with self.assertRaises(ValueError):
            PlanLine('A', 1, 1, 'M', 2, 200, 'test')

    def test_result_rejects_overspend(self):
        with self.assertRaises(ValueError):
            PlanResult(100, (PlanLine('A', 1, 2, 'M', 2, 200, 'test'),))

    def test_result_properties(self):
        result = EquipmentPlanner().calculate([row()], '1.50')
        self.assertEqual((result.spent, result.remaining, result.lines[0].deferred), (110, 40, 1))

    def test_export_is_independent_copy(self):
        result = EquipmentPlanner().calculate([row()], '2.20')
        export = result.to_dict()
        export['rows'][0]['Включено'] = 999
        self.assertEqual(result.lines[0].quantity, 2)

    def test_service_has_no_shared_scenario_state(self):
        service = EquipmentPlanner()
        first = service.calculate([row()], '2.20')
        second = service.calculate([row()], '0')
        self.assertEqual((first.spent, second.spent, first.spent), (220, 0, 220))

    def test_input_not_modified(self):
        rows = [row()]
        before = deepcopy(rows)
        EquipmentPlanner().calculate(rows, '2.20')
        self.assertEqual(rows, before)

    def test_facade_matches_service(self):
        rows = [row(), row(need='B', priority='3')]
        self.assertEqual(build_plan(rows, '2.20'), EquipmentPlanner().calculate(rows, '2.20').to_dict())

    def test_tied_price_uses_model_name(self):
        result = EquipmentPlanner().calculate([row(model='Z'), row(model='A')], '2.20')
        self.assertEqual(result.lines[0].model, 'A')

    def test_reversed_input_has_same_result(self):
        rows = [row(need='B'), row(need='A')]
        service = EquipmentPlanner()
        self.assertEqual(service.calculate(rows, '2.20'), service.calculate(list(reversed(rows)), '2.20'))

    def test_continue_for_covered_need(self):
        result = EquipmentPlanner().calculate([row(need='A', usable='2'), row(need='B')], '2.20')
        self.assertEqual([line.quantity for line in result.lines], [0, 2])

    def test_continue_for_no_admitted_offer(self):
        result = EquipmentPlanner().calculate([row(need='A', eligible='нет'), row(need='B')], '2.20')
        self.assertEqual([line.quantity for line in result.lines], [0, 2])
