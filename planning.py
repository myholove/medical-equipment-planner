"""Сервис расчёта. Не зависит от Streamlit, файловой системы и интерфейса."""
from models import Need, Offer, PlanLine, PlanResult
from validation import money, normalize


def parse_needs(rows):
    grouped = normalize(rows)
    return tuple(Need(item['name'], *item['signature'],
                      tuple(Offer(o['model'], o['price'], o['eligible']) for o in item['offers']))
                 for item in grouped.values())


class EquipmentPlanner:
    """Детерминированный базовый метод: приоритет, затем минимальная цена."""

    def calculate(self, rows, budget):
        limit = money(budget)
        needs = parse_needs(rows)
        remaining, lines = limit, []
        for need in sorted(needs, key=lambda n: (-n.priority, n.name.casefold())):
            if need.deficit == 0:
                lines.append(PlanLine(need.name, need.priority, 0, '', 0, 0,
                                     'Потребность покрыта имеющимся пригодным оборудованием.'))
                continue
            allowed = [offer for offer in need.offers if offer.eligible]
            if not allowed:
                lines.append(PlanLine(need.name, need.priority, need.deficit, '', 0, 0,
                                     'Нет вариантов с подтверждённым допуском.'))
                continue
            offer = min(allowed, key=lambda o: (o.price, o.model.casefold()))
            quantity = min(need.deficit, remaining // offer.price)
            cost = quantity * offer.price
            remaining -= cost
            reason = 'Выбрана минимальная цена среди допущенных моделей.'
            if quantity < need.deficit:
                reason += ' Бюджета недостаточно для полного покрытия.'
            lines.append(PlanLine(need.name, need.priority, need.deficit,
                                  offer.model, quantity, cost, reason))
        result = PlanResult(limit, tuple(lines))
        if result.remaining != remaining:
            raise RuntimeError('Нарушена независимая проверка бюджета.')
        return result
