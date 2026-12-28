// -*- coding: utf-8 -*-
/**
 * 零 eval 安全表达式解析器（Plant 3D Python 数学子集）
 * 支持：Tokenizer → Recursive-Descent AST → 依赖分析 / 数值求值 / Python 2.7+3 发射
 * 角度单位约定：sin/cos/tan/asin/acos/atan/atan2 均为弧度（rad），请配合 asRadiants(deg)/asDegrees(rad) 换算
 */

export const ALLOWED_FUNCTIONS = Object.freeze({
  sin: { arity: [1, 1], fn: Math.sin, py: 'sin', needsMath: false, sig: 'sin(rad)', unit: 'rad', descZh: '正弦（参数为弧度）', descEn: 'Sine (radians)', example: 'sin(asRadiants(30))' },
  cos: { arity: [1, 1], fn: Math.cos, py: 'cos', needsMath: false, sig: 'cos(rad)', unit: 'rad', descZh: '余弦（参数为弧度）', descEn: 'Cosine (radians)', example: 'cos(asRadiants(45))' },
  tan: { arity: [1, 1], fn: Math.tan, py: 'tan', needsMath: false, sig: 'tan(rad)', unit: 'rad', descZh: '正切（参数为弧度）', descEn: 'Tangent (radians)', example: 'tan(asRadiants(45))' },
  asin: { arity: [1, 1], fn: Math.asin, py: 'asin', needsMath: false, sig: 'asin(x)', unit: 'rad', descZh: '反正弦，返回弧度', descEn: 'Arc sine (returns radians)', example: 'asDegrees(asin(0.5))' },
  acos: { arity: [1, 1], fn: Math.acos, py: 'acos', needsMath: false, sig: 'acos(x)', unit: 'rad', descZh: '反余弦，返回弧度', descEn: 'Arc cosine (returns radians)', example: 'asDegrees(acos(0.5))' },
  atan: { arity: [1, 1], fn: Math.atan, py: 'atan', needsMath: false, sig: 'atan(x)', unit: 'rad', descZh: '反正切，返回弧度', descEn: 'Arc tangent (returns radians)', example: 'asDegrees(atan(1.0))' },
  atan2: { arity: [2, 2], fn: Math.atan2, py: 'atan2', needsMath: false, sig: 'atan2(y, x)', unit: 'rad', descZh: '二元反正切，返回弧度', descEn: 'Two-argument arctangent (radians)', example: 'asDegrees(atan2(H, L))' },
  sqrt: { arity: [1, 1], fn: Math.sqrt, py: 'sqrt', needsMath: false, sig: 'sqrt(x)', unit: '—', descZh: '平方根', descEn: 'Square root', example: 'sqrt(L * L + W * W)' },
  asRadiants: { arity: [1, 1], fn: x => (x * Math.PI) / 180, py: 'asRadiants', needsMath: false, sig: 'asRadiants(deg)', unit: 'deg→rad', descZh: 'Plant 3D 角度转弧度', descEn: 'Plant 3D degrees to radians', example: 'asRadiants(90)' },
  asDegrees: { arity: [1, 1], fn: x => (x * 180) / Math.PI, py: 'asDegrees', needsMath: false, sig: 'asDegrees(rad)', unit: 'rad→deg', descZh: 'Plant 3D 弧度转角度', descEn: 'Plant 3D radians to degrees', example: 'asDegrees(pi / 2)' },
  radians: { arity: [1, 1], fn: x => (x * Math.PI) / 180, py: 'asRadiants', needsMath: false, aliasOf: 'asRadiants', sig: 'radians(deg)', unit: 'deg→rad', descZh: '别名，生成为 asRadiants(deg)', descEn: 'Alias of asRadiants(deg)', example: 'radians(45)' },
  degrees: { arity: [1, 1], fn: x => (x * 180) / Math.PI, py: 'asDegrees', needsMath: false, aliasOf: 'asDegrees', sig: 'degrees(rad)', unit: 'rad→deg', descZh: '别名，生成为 asDegrees(rad)', descEn: 'Alias of asDegrees(rad)', example: 'degrees(pi)' },
  abs: { arity: [1, 1], fn: Math.abs, py: 'abs', needsMath: false, sig: 'abs(x)', unit: '—', descZh: '绝对值', descEn: 'Absolute value', example: 'abs(D1 - D2)' },
  min: { arity: [2, 16], fn: (...a) => Math.min(...a), py: 'min', needsMath: false, sig: 'min(a, b, ...)', unit: '—', descZh: '最小值', descEn: 'Minimum value', example: 'min(D1, D2)' },
  max: { arity: [2, 16], fn: (...a) => Math.max(...a), py: 'max', needsMath: false, sig: 'max(a, b, ...)', unit: '—', descZh: '最大值', descEn: 'Maximum value', example: 'max(T, 6.0)' },
  pow: { arity: [2, 2], fn: Math.pow, py: 'pow', needsMath: false, sig: 'pow(x, y)', unit: '—', descZh: '幂运算 x^y', descEn: 'Power x^y', example: 'pow(R, 2)' },
  exp: { arity: [1, 1], fn: Math.exp, py: 'exp', needsMath: false, sig: 'exp(x)', unit: '—', descZh: '自然指数 e^x', descEn: 'Exponential e^x', example: 'exp(0.5)' },
  log: { arity: [1, 2], fn: (x, b) => (b === undefined ? Math.log(x) : Math.log(x) / Math.log(b)), py: 'log', needsMath: false, sig: 'log(x[, base])', unit: '—', descZh: '自然对数或指定底对数', descEn: 'Natural or custom-base log', example: 'log(D)' },
  floor: { arity: [1, 1], fn: Math.floor, py: 'floor', needsMath: false, sig: 'floor(x)', unit: '—', descZh: '向下取整', descEn: 'Floor', example: 'floor(L / 10)' },
  ceil: { arity: [1, 1], fn: Math.ceil, py: 'ceil', needsMath: false, sig: 'ceil(x)', unit: '—', descZh: '向上取整', descEn: 'Ceiling', example: 'ceil(L / 10)' },
  round: { arity: [1, 2], fn: (x, n = 0) => { const p = 10 ** n; return Math.round(x * p) / p; }, py: 'round', needsMath: false, sig: 'round(x[, n])', unit: '—', descZh: '四舍五入（可选小数位）', descEn: 'Round to n decimals', example: 'round(D / 2, 1)' },
  hypot: { arity: [2, 2], fn: Math.hypot, py: 'hypot', needsMath: false, sig: 'hypot(x, y)', unit: 'mm', descZh: '直角三角形斜边长 √(x²+y²)', descEn: 'Hypotenuse sqrt(x²+y²)', example: 'hypot(L, H)' },
  areEqual: { arity: [2, 3], fn: (a, b, tol = 1e-4) => (Math.abs(a - b) <= tol ? 1 : 0), py: 'areEqual', needsMath: false, sig: 'areEqual(a, b[, tol])', unit: 'bool', descZh: 'Plant 3D 容差相等比较（默认 1e-4）', descEn: 'Plant 3D tolerance equality check', example: 'areEqual(D1, D2, 0.01)' }
});

export const ALLOWED_CONSTANTS = Object.freeze({
  pi: Math.PI
});

export const FUNCTION_DOCS = Object.freeze(
  Object.entries(ALLOWED_FUNCTIONS)
    .filter(([, meta]) => !meta.aliasOf)
    .map(([name, meta]) => Object.freeze({
      name,
      signature: meta.sig,
      unit: meta.unit,
      descZh: meta.descZh,
      descEn: meta.descEn,
      example: meta.example
    }))
);

const FORBIDDEN_IDENT_RE = /^__|^(?:eval|exec|compile|open|import|globals|locals|getattr|setattr|delattr|lambda|class|def|return)$/;

/**
 * 词法分析
 */
export function tokenize(input) {
  const src = String(input ?? '').trim();
  if (!src) {
    throw new Error('表达式不能为空');
  }
  const tokens = [];
  let i = 0;
  const n = src.length;

  while (i < n) {
    const ch = src[i];
    if (/\s/.test(ch)) {
      i++;
      continue;
    }

    // 数字字面量（支持小数与科学计数法）
    if (/\d/.test(ch) || (ch === '.' && i + 1 < n && /\d/.test(src[i + 1]))) {
      const start = i;
      let hasDot = false;
      let hasExp = false;
      while (i < n) {
        const c = src[i];
        if (/\d/.test(c)) {
          i++;
        } else if (c === '.' && !hasDot && !hasExp) {
          hasDot = true;
          i++;
        } else if ((c === 'e' || c === 'E') && !hasExp) {
          hasExp = true;
          i++;
          if (i < n && (src[i] === '+' || src[i] === '-')) i++;
        } else {
          break;
        }
      }
      const raw = src.slice(start, i);
      const val = Number(raw);
      if (!Number.isFinite(val)) {
        throw new Error(`非法数字字面量: ${raw}`);
      }
      tokens.push({ type: 'NUMBER', raw, value: val, isInt: !hasDot && !hasExp });
      continue;
    }

    // 标识符
    if (/[A-Za-z_]/.test(ch)) {
      const start = i;
      while (i < n && /[A-Za-z0-9_]/.test(src[i])) i++;
      const name = src.slice(start, i);
      if (FORBIDDEN_IDENT_RE.test(name)) {
        throw new Error(`禁止使用的标识符: ${name}`);
      }
      tokens.push({ type: 'IDENT', value: name });
      continue;
    }

    // 双字符运算符
    const two = src.slice(i, i + 2);
    if (two === '**' || two === '//') {
      tokens.push({ type: 'OP', value: two });
      i += 2;
      continue;
    }

    // 单字符运算符与分隔符
    if ('+-*/%'.includes(ch)) {
      tokens.push({ type: 'OP', value: ch });
      i++;
      continue;
    }
    if (ch === '(') { tokens.push({ type: 'LPAREN', value: '(' }); i++; continue; }
    if (ch === ')') { tokens.push({ type: 'RPAREN', value: ')' }); i++; continue; }
    if (ch === ',') { tokens.push({ type: 'COMMA', value: ',' }); i++; continue; }

    throw new Error(`非法字符或不支持的语法: "${ch}"`);
  }

  tokens.push({ type: 'EOF', value: '' });
  return tokens;
}

/**
 * 递归下降解析器：返回 AST
 */
export function parseExpr(input) {
  const tokens = tokenize(input);
  let pos = 0;
  const peek = () => tokens[pos];
  const consume = (expectedType) => {
    const tok = tokens[pos];
    if (expectedType && tok.type !== expectedType) {
      throw new Error(`语法错误：期望 ${expectedType}，实际为 "${tok.value || tok.type}"`);
    }
    pos++;
    return tok;
  };

  function parseAddSub() {
    let left = parseMulDiv();
    while (peek().type === 'OP' && (peek().value === '+' || peek().value === '-')) {
      const op = consume('OP').value;
      const right = parseMulDiv();
      left = { type: 'Binary', op, left, right };
    }
    return left;
  }

  function parseMulDiv() {
    let left = parseUnary();
    while (peek().type === 'OP' && (peek().value === '*' || peek().value === '/' || peek().value === '//' || peek().value === '%')) {
      const op = consume('OP').value;
      const right = parseUnary();
      left = { type: 'Binary', op, left, right };
    }
    return left;
  }

  function parseUnary() {
    if (peek().type === 'OP' && (peek().value === '+' || peek().value === '-')) {
      const op = consume('OP').value;
      const arg = parseUnary();
      return { type: 'Unary', op, arg };
    }
    return parsePower();
  }

  function parsePower() {
    let base = parsePrimary();
    if (peek().type === 'OP' && peek().value === '**') {
      consume('OP');
      const exp = parseUnary(); // 右结合，支持 2**-3
      return { type: 'Binary', op: '**', left: base, right: exp };
    }
    return base;
  }

  function parsePrimary() {
    const tok = peek();
    if (tok.type === 'NUMBER') {
      consume('NUMBER');
      return { type: 'Number', value: tok.value, raw: tok.raw, isInt: tok.isInt };
    }
    if (tok.type === 'IDENT') {
      const name = consume('IDENT').value;
      if (peek().type === 'LPAREN') {
        const spec = ALLOWED_FUNCTIONS[name];
        if (!spec) {
          throw new Error(`不支持的函数调用: ${name}()`);
        }
        consume('LPAREN');
        const args = [];
        if (peek().type !== 'RPAREN') {
          args.push(parseAddSub());
          while (peek().type === 'COMMA') {
            consume('COMMA');
            args.push(parseAddSub());
          }
        }
        consume('RPAREN');
        if (args.length < spec.arity[0] || args.length > spec.arity[1]) {
          throw new Error(`函数 ${name}() 参数个数错误，期望 ${spec.arity[0]}..${spec.arity[1]} 个`);
        }
        return { type: 'Call', name, args };
      }
      return { type: 'Ident', name };
    }
    if (tok.type === 'LPAREN') {
      consume('LPAREN');
      const expr = parseAddSub();
      consume('RPAREN');
      return { type: 'Group', expr };
    }
    throw new Error(`意外的符号: "${tok.value || 'EOF'}"`);
  }

  const ast = parseAddSub();
  if (peek().type !== 'EOF') {
    throw new Error(`表达式末尾存在多余符号: "${peek().value}"`);
  }
  return ast;
}

/**
 * 提取表达式中引用的全部变量/参数名（排除白名单常量与函数名）
 */
export function extractIdentifiers(input) {
  const ast = typeof input === 'string' || typeof input === 'number' ? parseExpr(String(input)) : input;
  const ids = new Set();
  function walk(node) {
    if (!node) return;
    if (node.type === 'Ident') {
      if (!(node.name in ALLOWED_CONSTANTS)) {
        ids.add(node.name);
      }
    } else if (node.type === 'Unary') {
      walk(node.arg);
    } else if (node.type === 'Binary') {
      walk(node.left);
      walk(node.right);
    } else if (node.type === 'Group') {
      walk(node.expr);
    } else if (node.type === 'Call') {
      node.args.forEach(walk);
    }
  }
  walk(ast);
  return ids;
}

/**
 * 在给定环境变量表 env 下安全求值
 */
export function evalExpr(input, env = {}) {
  try {
    const ast = typeof input === 'string' || typeof input === 'number' ? parseExpr(String(input)) : input;
    function evalNode(node) {
      switch (node.type) {
        case 'Number':
          return node.value;
        case 'Ident': {
          if (node.name in ALLOWED_CONSTANTS) return ALLOWED_CONSTANTS[node.name];
          if (Object.prototype.hasOwnProperty.call(env, node.name)) {
            const v = Number(env[node.name]);
            if (!Number.isFinite(v)) throw new Error(`变量 ${node.name} 的值无效`);
            return v;
          }
          throw new Error(`未定义的参数或变量: ${node.name}`);
        }
        case 'Group':
          return evalNode(node.expr);
        case 'Unary': {
          const v = evalNode(node.arg);
          return node.op === '-' ? -v : +v;
        }
        case 'Binary': {
          const l = evalNode(node.left);
          const r = evalNode(node.right);
          if (node.op === '+') return l + r;
          if (node.op === '-') return l - r;
          if (node.op === '*') return l * r;
          if (node.op === '/') {
            if (r === 0) throw new Error('除数不能为 0');
            return l / r;
          }
          if (node.op === '//') {
            if (r === 0) throw new Error('整除除数不能为 0');
            return Math.floor(l / r);
          }
          if (node.op === '%') {
            if (r === 0) throw new Error('取模除数不能为 0');
            return ((l % r) + r) % r;
          }
          if (node.op === '**') return l ** r;
          throw new Error(`未知运算符: ${node.op}`);
        }
        case 'Call': {
          const spec = ALLOWED_FUNCTIONS[node.name];
          const vals = node.args.map(evalNode);
          const res = spec.fn(...vals);
          if (!Number.isFinite(res)) throw new Error(`函数 ${node.name}() 计算结果非有限数`);
          return res;
        }
        default:
          throw new Error(`未知 AST 节点: ${node.type}`);
      }
    }
    const value = evalNode(ast);
    if (!Number.isFinite(value)) {
      return { ok: false, value: NaN, error: '求值结果为 NaN 或无穷大' };
    }
    return { ok: true, value, error: null };
  } catch (err) {
    return { ok: false, value: NaN, error: err.message };
  }
}

/**
 * 将表达式发射为 Python 2.7/3 兼容代码（对 `/` 除数为整数字面量时自动补 `.0` 防止 Python 2.7 整除截断）
 */
export function emitPythonExpr(input) {
  const ast = typeof input === 'string' || typeof input === 'number' ? parseExpr(String(input)) : input;
  let needsMathImport = false;

  function emit(node, forceFloat = false) {
    switch (node.type) {
      case 'Number': {
        if (forceFloat && node.isInt) {
          return `${node.raw}.0`;
        }
        return node.raw;
      }
      case 'Ident':
        return node.name;
      case 'Group':
        return `(${emit(node.expr)})`;
      case 'Unary':
        return `${node.op}${emit(node.arg, forceFloat)}`;
      case 'Binary': {
        if (node.op === '/') {
          // Python 2.7 整除保护：若右操作数是整数字面量，转为浮点如 2.0
          const leftCode = emit(node.left, false);
          const rightCode = emit(node.right, true);
          return `${leftCode} / ${rightCode}`;
        }
        return `${emit(node.left)} ${node.op} ${emit(node.right)}`;
      }
      case 'Call': {
        const spec = ALLOWED_FUNCTIONS[node.name];
        if (spec.needsMath) needsMathImport = true;
        return `${spec.py}(${node.args.map(a => emit(a)).join(', ')})`;
      }
      default:
        throw new Error(`无法发射 AST 节点: ${node.type}`);
    }
  }

  return { code: emit(ast), needsMathImport };
}
