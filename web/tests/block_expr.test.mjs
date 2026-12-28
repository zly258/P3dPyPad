import test from 'node:test';
import assert from 'node:assert/strict';
import {
  tokenize,
  parseExpr,
  evalExpr,
  emitPythonExpr,
  extractIdentifiers
} from '../src/block/expr.js';

test('expr: arithmetic precedence, unary operators, and parentheses', () => {
  assert.equal(evalExpr('2 + 3 * 4').value, 14);
  assert.equal(evalExpr('(2 + 3) * 4').value, 20);
  assert.equal(evalExpr('-D / 2.0 + 5', { D: 100 }).value, -45);
  assert.equal(evalExpr('2 ** 3 ** 2').value, 512);
  assert.equal(evalExpr('10 - 3 - 2').value, 5);
});

test('expr: whitelisted math functions and constants', () => {
  const res1 = evalExpr('sin(radians(30))');
  assert.equal(res1.ok, true);
  assert.ok(Math.abs(res1.value - 0.5) < 1e-9);

  const res2 = evalExpr('sqrt(3**2 + 4**2)');
  assert.equal(res2.ok, true);
  assert.equal(res2.value, 5);

  const res3 = evalExpr('max(D1, D2) + min(A, B)', { D1: 100, D2: 150, A: 12, B: 8 });
  assert.equal(res3.ok, true);
  assert.equal(res3.value, 158);

  const res4 = evalExpr('abs(-7.5) + round(2.6)');
  assert.equal(res4.ok, true);
  assert.equal(res4.value, 10.5);

  const res5 = evalExpr('pi * 2');
  assert.equal(res5.ok, true);
  assert.ok(Math.abs(res5.value - Math.PI * 2) < 1e-9);
});

test('expr: Python 2.7 integer division protection and math import detection', () => {
  assert.equal(emitPythonExpr('1 / 2').code, '1 / 2.0');
  assert.equal(emitPythonExpr('D / 2').code, 'D / 2.0');
  assert.equal(emitPythonExpr('D / 2.0').code, 'D / 2.0');

  const pyTrig = emitPythonExpr('sin(radians(A))');
  assert.equal(pyTrig.code, 'sin(asRadiants(A))');
  assert.equal(pyTrig.needsMathImport, false);

  const pyFloor = emitPythonExpr('floor(D / 2)');
  assert.equal(pyFloor.code, 'floor(D / 2.0)');
  assert.equal(pyFloor.needsMathImport, false);
});

test('expr: extractIdentifiers returns variable names excluding whitelisted functions/constants', () => {
  const ids = extractIdentifiers('max(D1, D2) / 2.0 + sin(radians(A)) + pi');
  assert.deepEqual([...ids].sort(), ['A', 'D1', 'D2']);
});

test('expr: rejects unknown identifiers, forbidden calls, and code injection', () => {
  const undef = evalExpr('UNKNOWN_VAR + 1', { D: 10 });
  assert.equal(undef.ok, false);

  const dangerous = [
    '__import__("os").system("ls")',
    'eval("1+1")',
    'open("/etc/passwd")',
    'a; b',
    'a[0]',
    'a.b',
    'lambda x: x'
  ];
  for (const expr of dangerous) {
    const r = evalExpr(expr, { a: 1, b: 2 });
    assert.equal(r.ok, false, `Should reject dangerous expression: ${expr}`);
    assert.throws(() => emitPythonExpr(expr), `emitPythonExpr should reject: ${expr}`);
  }
});

test('expr: tokenize and parseExpr reject empty or malformed expressions', () => {
  assert.throws(() => parseExpr(''));
  assert.throws(() => parseExpr('1 + * 2'));
  assert.throws(() => parseExpr('(1 + 2'));
  assert.throws(() => tokenize('1 @ 2'));
});

test('expr: Plant 3D real function whitelist (asRadiants, asDegrees, hypot, areEqual, pow, exp, log)', () => {
  assert.equal(emitPythonExpr('sin(asRadiants(30))').code, 'sin(asRadiants(30))');
  assert.equal(emitPythonExpr('degrees(pi / 2)').code, 'asDegrees(pi / 2.0)');
  assert.equal(emitPythonExpr('hypot(3, 4)').code, 'hypot(3, 4)');
  assert.equal(emitPythonExpr('areEqual(D1, D2, 0.01)').code, 'areEqual(D1, D2, 0.01)');

  const r1 = evalExpr('hypot(3, 4)', {});
  assert.equal(r1.ok, true);
  assert.equal(r1.value, 5);

  const r2 = evalExpr('asDegrees(asRadiants(90))', {});
  assert.equal(r2.ok, true);
  assert.ok(Math.abs(r2.value - 90) < 1e-6);

  const r3 = evalExpr('areEqual(10.0, 10.00001)', {});
  assert.equal(r3.ok, true);
  assert.equal(r3.value, 1);

  const bad = evalExpr('tan2(1, 2)', {});
  assert.equal(bad.ok, false);
});
