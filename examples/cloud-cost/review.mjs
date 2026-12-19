// A model proposes a tool call. The host owns the evidence and the allowed actions.
export function review(call, periods) {
  if (call?.name !== 'compare_unit_cost' || !call.arguments ||
      typeof call.arguments !== 'object' || Array.isArray(call.arguments) ||
      Object.keys(call.arguments).length > 0) {
    return {status: 'denied'};
  }
  const [before, after] = periods;
  if (![before, after].every(p => Number.isSafeInteger(p?.cents) && p.cents > 0 &&
      Number.isSafeInteger(p.orders) && p.orders > 0)) {
    return {status: 'insufficient_data'};
  }
  const change = (a, b) => Math.round(100 * (b / a - 1));
  return {
    status: 'evidence',
    spendChangePct: change(before.cents, after.cents),
    ordersChangePct: change(before.orders, after.orders),
    unitCostChangePct: change(before.cents / before.orders, after.cents / after.orders),
  };
}
