import {test} from 'node:test';
import assert from 'node:assert/strict';
import {review} from './review.mjs';

const periods = [{cents: 100000, orders: 10000}, {cents: 140000, orders: 20000}];
const read = {name: 'compare_unit_cost', arguments: {}};

test('spend rises 40% while cost per order falls 30%', () => {
  assert.deepEqual(review(read, periods), {
    status: 'evidence', spendChangePct: 40, ordersChangePct: 100, unitCostChangePct: -30,
  });
});

test('a missing denominator prevents a comparison', () => {
  assert.deepEqual(review(read, [periods[0], {cents: 140000, orders: 0}]),
    {status: 'insufficient_data'});
});

test('the agent cannot scale a service', () => {
  assert.deepEqual(review({name: 'scale', arguments: {replicas: 1}}, periods), {status: 'denied'});
});

test('the agent cannot select another customer', () => {
  assert.deepEqual(review({...read, arguments: {customer: 'other'}}, periods), {status: 'denied'});
});
