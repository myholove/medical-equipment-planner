"""Неизменяемые объекты предметной области. Денежные значения — копейки."""
from dataclasses import dataclass
from decimal import Decimal


def nonnegative(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f'{name}: требуется неотрицательное целое число.')


@dataclass(frozen=True, slots=True)
class Offer:
    model: str
    price: int
    eligible: bool

    def __post_init__(self):
        nonnegative(self.price, 'Цена')
        if self.price == 0 or not self.model.strip() or type(self.eligible) is not bool:
            raise ValueError('Некорректный вариант оборудования.')


@dataclass(frozen=True, slots=True)
class Need:
    name: str
    required: int
    usable: int
    priority: int
    offers: tuple[Offer, ...]

    def __post_init__(self):
        for name in ('required', 'usable', 'priority'):
            nonnegative(getattr(self, name), name)
        if self.priority == 0 or not self.name.strip():
            raise ValueError('Нужны название и положительный приоритет.')
        if type(self.offers) is not tuple or not self.offers or any(not isinstance(o, Offer) for o in self.offers):
            raise ValueError('Нужен непустой кортеж вариантов оборудования.')

    @property
    def deficit(self):
        return max(self.required - self.usable, 0)


@dataclass(frozen=True, slots=True)
class PlanLine:
    need: str
    priority: int
    deficit: int
    model: str
    quantity: int
    cost: int
    reason: str

    def __post_init__(self):
        for name in ('priority', 'deficit', 'quantity', 'cost'):
            nonnegative(getattr(self, name), name)
        if self.quantity > self.deficit or (self.quantity == 0 and self.cost != 0):
            raise ValueError('Нарушена согласованность позиции плана.')

    @property
    def deferred(self):
        return self.deficit - self.quantity

    def to_dict(self):
        return {'Потребность': self.need, 'Приоритет': self.priority, 'Дефицит': self.deficit,
                'Модель': self.model, 'Включено': self.quantity, 'Отложено': self.deferred,
                'Стоимость, руб.': format(Decimal(self.cost) / 100, '.2f'), 'Объяснение': self.reason}


@dataclass(frozen=True, slots=True)
class PlanResult:
    budget: int
    lines: tuple[PlanLine, ...]
    status: str = 'Базовый план; оптимальность не доказана'

    def __post_init__(self):
        nonnegative(self.budget, 'Бюджет')
        if type(self.lines) is not tuple or any(not isinstance(line, PlanLine) for line in self.lines):
            raise ValueError('Позиции результата должны быть кортежем PlanLine.')
        if self.spent > self.budget:
            raise ValueError('План превышает бюджет.')

    @property
    def spent(self):
        return sum(line.cost for line in self.lines)

    @property
    def remaining(self):
        return self.budget - self.spent

    def to_dict(self):
        return {'rows': [line.to_dict() for line in self.lines], 'spent': self.spent,
                'remaining': self.remaining, 'status': self.status}
