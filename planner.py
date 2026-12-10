"""Совместимый интерфейс ЛР1–ЛР2 поверх классов ЛР3."""
from validation import FIELDS, InputError, integer, money, normalize, read_csv, export_csv
from planning import EquipmentPlanner


def build_plan(rows, budget):
    return EquipmentPlanner().calculate(rows, budget).to_dict()
