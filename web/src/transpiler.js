// -*- coding: utf-8 -*-
/**
 * AutoCAD Plant 3D 构件 Python 脚本浏览器端极速转译与沙箱执行引擎
 * 针对 Plant 3D 参数化构件脚本语法进行针对性解析、参数提取与 WebAssembly 几何造型映射
 */

export function toRadians(deg) {
  return (Number(deg) * Math.PI) / 180.0;
}

export function toDegrees(rad) {
  return (Number(rad) * 180.0) / Math.PI;
}

export function range(...args) {
  let start = 0, stop = 0, step = 1;
  if (args.length === 1) {
    stop = Number(args[0]);
  } else if (args.length === 2) {
    start = Number(args[0]);
    stop = Number(args[1]);
  } else if (args.length >= 3) {
    start = Number(args[0]);
    stop = Number(args[1]);
    step = Number(args[2]);
  }
  const res = [];
  if (step > 0) {
    for (let i = start; i < stop; i += step) res.push(i);
  } else if (step < 0) {
    for (let i = start; i > stop; i += step) res.push(i);
  }
  return res;
}


const JS_RESERVED_WORDS = new Set([
  'do', 'let', 'const', 'var', 'function', 'new', 'delete', 'of',
  'typeof', 'instanceof', 'void', 'this', 'export', 'super',
  'switch', 'case', 'default', 'catch', 'throw', 'debugger',
  'static', 'enum', 'await', 'implements', 'interface',
  'package', 'private', 'protected', 'public'
]);

function safeJsIdent(name) {
  return JS_RESERVED_WORDS.has(name) ? `__py_${name}` : name;
}

/**
 * 将 Python 代码片段中与 JS 保留字冲突的标识符安全重命名（跳过字符串字面量、属性访问 .prop 与对象键 { key: }）
 */
function renameJsReservedIdents(code) {
  if (!code) return code;
  let out = '';
  let i = 0;
  const n = code.length;
  while (i < n) {
    const c = code[i];
    if (c === "'" || c === '"') {
      const q = c;
      out += c;
      i++;
      while (i < n && code[i] !== q) {
        if (code[i] === '\\' && i + 1 < n) {
          out += code[i] + code[i + 1];
          i += 2;
        } else {
          out += code[i++];
        }
      }
      if (i < n) out += code[i++];
      continue;
    }
    if (/[A-Za-z_]/.test(c)) {
      const start = i;
      while (i < n && /[A-Za-z0-9_]/.test(code[i])) i++;
      const ident = code.slice(start, i);

      // 查找前一个非空白字符
      let prevIdx = out.length - 1;
      while (prevIdx >= 0 && /\s/.test(out[prevIdx])) prevIdx--;
      const prevCh = prevIdx >= 0 ? out[prevIdx] : '';

      // 查找后一个非空白字符
      let nextIdx = i;
      while (nextIdx < n && /\s/.test(code[nextIdx])) nextIdx++;
      const nextCh = nextIdx < n ? code[nextIdx] : '';

      const isPropAccess = prevCh === '.';
      const isObjKey = nextCh === ':' && (prevCh === '{' || prevCh === ',');
      if (!isPropAccess && !isObjKey && JS_RESERVED_WORDS.has(ident)) {
        out += `__py_${ident}`;
      } else {
        out += ident;
      }
      continue;
    }
    out += c;
    i++;
  }
  return out;
}

/**
 * 字符串安全地将 obj.method(args...) 改写为 helper(obj, args...) 或直接替换方法名
 */
function rewriteMethodCall(code, methodName, helperName, directRename = null) {
  if (!code || !code.includes('.' + methodName)) return code;
  let out = '';
  let i = 0;
  const n = code.length;
  const mLen = methodName.length;

  while (i < n) {
    const c = code[i];
    if (c === "'" || c === '"') {
      const q = c;
      out += c;
      i++;
      while (i < n && code[i] !== q) {
        if (code[i] === '\\' && i + 1 < n) {
          out += code[i] + code[i + 1];
          i += 2;
        } else {
          out += code[i++];
        }
      }
      if (i < n) out += code[i++];
      continue;
    }

    if (c === '.' && code.startsWith(methodName, i + 1)) {
      const afterName = i + 1 + mLen;
      let pIdx = afterName;
      while (pIdx < n && /\s/.test(code[pIdx])) pIdx++;
      if (pIdx < n && code[pIdx] === '(') {
        if (directRename) {
          out += '.' + directRename + '(';
          i = pIdx + 1;
          continue;
        }
        // 找到调用参数列表的闭合 ')'
        let depth = 1;
        let k = pIdx + 1;
        while (k < n && depth > 0) {
          const ch = code[k];
          if (ch === "'" || ch === '"') {
            const q = ch;
            k++;
            while (k < n && code[k] !== q) {
              if (code[k] === '\\') k++;
              k++;
            }
          } else if (ch === '(' || ch === '[' || ch === '{') {
            depth++;
          } else if (ch === ')' || ch === ']' || ch === '}') {
            depth--;
            if (depth === 0) break;
          }
          k++;
        }
        if (depth === 0) {
          // 向前回溯提取 receiver 表达式（支持 a.b[0].c）
          let endRec = out.length;
          while (endRec > 0 && /\s/.test(out[endRec - 1])) endRec--;
          let startRec = endRec;
          while (startRec > 0) {
            const ch = out[startRec - 1];
            if (/[A-Za-z0-9_.]/.test(ch)) {
              startRec--;
            } else if (ch === ')' || ch === ']') {
              const closeCh = ch;
              const openCh = closeCh === ')' ? '(' : '[';
              let bd = 1;
              startRec--;
              while (startRec > 0 && bd > 0) {
                startRec--;
                if (out[startRec] === closeCh) bd++;
                else if (out[startRec] === openCh) bd--;
              }
            } else {
              break;
            }
          }
          if (startRec < endRec) {
            const receiver = out.slice(startRec, endRec);
            const rawArgs = code.slice(pIdx + 1, k).trim();
            const innerArgs = rewriteMethodCall(rawArgs, methodName, helperName, directRename);
            out = out.slice(0, startRec) + (innerArgs ? `${helperName}(${receiver}, ${innerArgs})` : `${helperName}(${receiver})`);
            i = k + 1;
            continue;
          }
        }
      }
    }
    out += c;
    i++;
  }
  return out;
}

/**
 * 将 Python 字符串 % 格式化 ("..." % rhs / '...' % rhs) 转为 __pyFormat("...", rhs)
 * 仅在左侧是字符串字面量时触发，避免干扰数值取模 a % b
 */
function convertPythonStringFormat(code) {
  if (!code || !code.includes('%')) return code;
  let out = '';
  let i = 0;
  const n = code.length;
  while (i < n) {
    const c = code[i];
    if (c === "'" || c === '"') {
      const q = c;
      const strStart = i;
      i++;
      while (i < n && code[i] !== q) {
        if (code[i] === '\\' && i + 1 < n) i += 2;
        else i++;
      }
      if (i < n) i++;
      const strLit = code.slice(strStart, i);

      let j = i;
      while (j < n && /\s/.test(code[j])) j++;
      if (j < n && code[j] === '%' && code[j + 1] !== '=') {
        j++;
        while (j < n && /\s/.test(code[j])) j++;
        // 扫描右侧单个表达式（括号/数组/调用/属性链/一元运算）
        const rhsStart = j;
        let depth = 0;
        while (j < n) {
          const ch = code[j];
          if (ch === "'" || ch === '"') {
            const rq = ch;
            j++;
            while (j < n && code[j] !== rq) {
              if (code[j] === '\\' && j + 1 < n) j += 2;
              else j++;
            }
            if (j < n) j++;
            continue;
          }
          if (ch === '(' || ch === '[' || ch === '{') {
            depth++;
            j++;
            continue;
          }
          if (ch === ')' || ch === ']' || ch === '}') {
            if (depth === 0) break;
            depth--;
            j++;
            continue;
          }
          if (depth === 0) {
            if (ch === ',' || ch === ';' || ch === '?' || ch === ':') break;
            if ((ch === '+' || ch === '-') && j > rhsStart) break;
            if (ch === '=' || ch === '!' || ch === '<' || ch === '>' || ch === '&' || ch === '|') break;
          }
          j++;
        }
        const rhs = code.slice(rhsStart, j).trim();
        if (rhs) {
          out += `__pyFormat(${strLit}, ${convertPythonStringFormat(rhs)})`;
          i = j;
          continue;
        }
      }
      out += strLit;
      continue;
    }
    out += c;
    i++;
  }
  return out;
}

/**
 * 从 Python 脚本中提取元数据、构件信息与默认参数列表
 */
export function extractScriptMetadata(pyCode) {
  const meta = {
    functionName: '',
    title: '参数化构件',
    description: '',
    params: []
  };

  if (!pyCode) return meta;

  let activateEndIdx = -1;
  const actStartMatch = /@activate\s*\(/.exec(pyCode);
  if (actStartMatch) {
    const openIdx = actStartMatch.index + actStartMatch[0].length - 1;
    let i = openIdx + 1;
    let depth = 1;
    const n = pyCode.length;
    while (i < n && depth > 0) {
      const ch = pyCode[i];
      if (ch === '#') {
        while (i < n && pyCode[i] !== '\n') i++;
        continue;
      }
      if (ch === '"' || ch === "'") {
        const triple = pyCode.slice(i, i + 3) === ch.repeat(3);
        const quote = triple ? ch.repeat(3) : ch;
        i += quote.length;
        while (i < n) {
          if (pyCode[i] === '\\' && i + 1 < n) { i += 2; continue; }
          if (triple ? pyCode.slice(i, i + 3) === quote : pyCode[i] === quote) {
            i += quote.length;
            break;
          }
          i++;
        }
        continue;
      }
      if (ch === '(') depth++;
      else if (ch === ')') {
        depth--;
        if (depth === 0) {
          activateEndIdx = i + 1;
          const actStr = pyCode.slice(openIdx + 1, i);
          const shortMatch = actStr.match(/TooltipShort\s*=\s*[uUrR]?["']([^"']+)["']/);
          const longMatch = actStr.match(/TooltipLong\s*=\s*[uUrR]?["']([^"']+)["']/);
          if (shortMatch) meta.title = shortMatch[1].trim();
          if (longMatch) meta.description = longMatch[1].trim();
          break;
        }
      }
      i++;
    }
  }

  const paramDescriptions = {};
  const paramRegex = /@param\s*\(\s*([A-Za-z0-9_]+)\s*=\s*([^,\)]+)(?:[\s\S]*?TooltipShort\s*=\s*[uU]?["']([^"']+)["'])?(?:[\s\S]*?TooltipLong\s*=\s*[uU]?["']([^"']+)["'])?/g;
  let pMatch;
  while ((pMatch = paramRegex.exec(pyCode)) !== null) {
    const pName = pMatch[1];
    const pType = (pMatch[2] || '').trim();
    const pShort = pMatch[3] || '';
    const pLong = pMatch[4] || '';
    paramDescriptions[pName] = {
      type: pType,
      short: pShort,
      long: pLong
    };
  }

  // 优先匹配 @activate 之后的入口函数 def，避免被写在前面的辅助函数（如 def _hex_x(s, W, H):）截胡
  const searchArea = activateEndIdx > 0
    ? pyCode.substring(activateEndIdx)
    : pyCode;
  const defMatch =
    searchArea.match(/def\s+([A-Za-z0-9_]+)\s*\(\s*s\s*,?([\s\S]*?)\)\s*:/) ||
    pyCode.match(/def\s+([A-Za-z0-9_]+)\s*\(\s*s\s*,?([\s\S]*?)\)\s*:/);
  if (defMatch) {
    meta.functionName = defMatch[1];
    if (meta.title === '参数化构件') {
      meta.title = meta.functionName;
    }

    const rawParams = defMatch[2];
    const paramTokens = rawParams.split(',');
    for (let token of paramTokens) {
      token = token.trim();
      if (!token || token.startsWith('**') || token.startsWith('*')) continue;

      const eqIdx = token.indexOf('=');
      let name = token;
      let defaultVal = null;
      if (eqIdx !== -1) {
        name = token.substring(0, eqIdx).trim();
        let valStr = token.substring(eqIdx + 1).trim();
        if (valStr.startsWith('u"') || valStr.startsWith("u'")) valStr = valStr.substring(1);
        if ((valStr.startsWith('"') && valStr.endsWith('"')) || (valStr.startsWith("'") && valStr.endsWith("'"))) {
          defaultVal = valStr.substring(1, valStr.length - 1);
        } else if (!isNaN(Number(valStr))) {
          defaultVal = Number(valStr);
        } else {
          defaultVal = valStr;
        }
      }

      const pDesc = paramDescriptions[name] || {};
      meta.params.push({
        name,
        defaultValue: defaultVal,
        label: pDesc.short || name,
        description: pDesc.long || '',
        type: typeof defaultVal === 'number' ? 'number' : 'string'
      });
    }
  }

  return meta;
}

/**
 * 转换 Python 函数调用中的关键字参数为 JS 对象参数 (采用精准括号平衡扫描)
 */
function convertKwargsInLine(line) {
  let res = '';
  let i = 0;
  while (i < line.length) {
    const match = line.substring(i).match(/\b([A-Z0-9_]+)\s*\(\s*s\s*,\s*/);
    if (!match) {
      res += line.substring(i);
      break;
    }
    const funcName = match[1];
    const matchIndex = i + match.index;
    res += line.substring(i, matchIndex);

    const startArgs = matchIndex + match[0].length;
    let depth = 1;
    let endArgs = -1;
    for (let j = startArgs; j < line.length; j++) {
      const c = line[j];
      if (c === '(' || c === '[' || c === '{') depth++;
      else if (c === ')' || c === ']' || c === '}') {
        depth--;
        if (depth === 0) {
          endArgs = j;
          break;
        }
      }
    }

    if (endArgs === -1) {
      res += line.substring(matchIndex);
      break;
    }

    const argsStr = line.substring(startArgs, endArgs);
    if (!argsStr.includes('=')) {
      res += `${funcName}(s, ${argsStr})`;
      i = endArgs + 1;
      continue;
    }

    const parts = [];
    let cur = '';
    let d = 0;
    for (let k = 0; k < argsStr.length; k++) {
      const c = argsStr[k];
      if (c === '(' || c === '[' || c === '{') d++;
      else if (c === ')' || c === ']' || c === '}') d--;
      else if (c === ',' && d === 0) {
        parts.push(cur.trim());
        cur = '';
        continue;
      }
      cur += c;
    }
    if (cur.trim()) parts.push(cur.trim());

    const positional = [];
    const kwargs = [];
    for (let part of parts) {
      const eqIdx = part.indexOf('=');
      if (eqIdx !== -1 && part[eqIdx - 1] !== '=' && part[eqIdx + 1] !== '=' && part[eqIdx - 1] !== '!' && part[eqIdx - 1] !== '<' && part[eqIdx - 1] !== '>') {
        const k = part.substring(0, eqIdx).trim();
        const v = part.substring(eqIdx + 1).trim();
        kwargs.push(`${k}: ${v}`);
      } else {
        positional.push(part);
      }
    }

    if (kwargs.length > 0) {
      if (positional.length === 0) {
        res += `${funcName}(s, { ${kwargs.join(', ')} })`;
      } else {
        res += `${funcName}(s, ${positional.join(', ')}, { ${kwargs.join(', ')} })`;
      }
    } else {
      res += `${funcName}(s, ${argsStr})`;
    }
    i = endArgs + 1;
  }
  return res;
}

/**
 * 转换 Python 三元表达式: A if COND else B -> ((COND) ? (A) : (B))
 */
function convertPythonTernary(str) {
  let s = str;
  let guard = 0;
  while (guard++ < 20) {
    const ifIdx = s.indexOf(' if ');
    if (ifIdx === -1) break;

    let depth = 0;
    let elseIdx = -1;
    for (let i = ifIdx + 4; i < s.length; i++) {
      const c = s[i];
      if (c === '(' || c === '[' || c === '{') depth++;
      else if (c === ')' || c === ']' || c === '}') {
        if (depth === 0) break;
        depth--;
      } else if (depth === 0 && s.substring(i, i + 6) === ' else ') {
        elseIdx = i;
        break;
      }
    }
    if (elseIdx === -1) break;

    const cond = s.substring(ifIdx + 4, elseIdx).trim();

    let bDepth = 0;
    let startIdx = 0;
    for (let i = ifIdx - 1; i >= 0; i--) {
      const c = s[i];
      if (c === ')' || c === ']' || c === '}') bDepth++;
      else if (c === '(' || c === '[' || c === '{') {
        if (bDepth === 0) { startIdx = i + 1; break; }
        bDepth--;
      } else if (bDepth === 0 && (c === ',' || c === '=' || c === ';')) {
        startIdx = i + 1;
        break;
      }
    }
    const truePart = s.substring(startIdx, ifIdx).trim();

    let fDepth = 0;
    let endIdx = s.length;
    for (let i = elseIdx + 6; i < s.length; i++) {
      const c = s[i];
      if (c === '(' || c === '[' || c === '{') fDepth++;
      else if (c === ')' || c === ']' || c === '}') {
        if (fDepth === 0) { endIdx = i; break; }
        fDepth--;
      } else if (fDepth === 0 && (c === ',' || c === ';')) {
        endIdx = i;
        break;
      }
    }
    const falsePart = s.substring(elseIdx + 6, endIdx).trim();

    const replacement = '((' + convertPythonCondition(cond) + ') ? (' + truePart + ') : (' + falsePart + '))';
    s = s.substring(0, startIdx) + (startIdx > 0 && (s[startIdx - 1] === '=' || s[startIdx - 1] === ',') ? ' ' : '') + replacement + s.substring(endIdx);
  }
  return s;
}

function convertTuplesToArrays(line) {
  // 1. Python 单元素元组 (x,) -> [x]
  line = line.replace(/\(\s*([^(),]+)\s*,\s*\)/g, '[$1]');

  // 2. 通用元组解析: 如果括号前不是函数名，且括号顶层包含逗号，转为数组 [...]
  const keywords = new Set(['in', 'return', 'yield', 'if', 'else', 'and', 'or', 'not', 'of']);

  function transform(s) {
    let res = '';
    let i = 0;
    while (i < s.length) {
      const c = s[i];
      if (c === "'" || c === '"') {
        const q = c;
        res += c;
        i++;
        while (i < s.length && s[i] !== q) {
          if (s[i] === '\\') res += s[i++];
          if (i < s.length) res += s[i++];
        }
        if (i < s.length) res += s[i++];
        continue;
      }

      if (c === '(') {
        let j = res.length - 1;
        while (j >= 0 && /\s/.test(res[j])) j--;
        let isFuncCall = false;
        if (j >= 0 && /[A-Za-z0-9_]/.test(res[j])) {
          let wordEnd = j + 1;
          while (j >= 0 && /[A-Za-z0-9_]/.test(res[j])) j--;
          const word = res.substring(j + 1, wordEnd);
          if (!keywords.has(word)) {
            isFuncCall = true;
          }
        }

        let depth = 1;
        let k = i + 1;
        let hasCommaAtDepth0 = false;
        let inS = false, inD = false;
        while (k < s.length && depth > 0) {
          const ch = s[k];
          if (ch === "'" && !inD && s[k - 1] !== '\\') inS = !inS;
          else if (ch === '"' && !inS && s[k - 1] !== '\\') inD = !inD;
          else if (!inS && !inD) {
            if (ch === '(' || ch === '[' || ch === '{') depth++;
            else if (ch === ')' || ch === ']' || ch === '}') {
              depth--;
              if (depth === 0) break;
            } else if (ch === ',' && depth === 1) {
              hasCommaAtDepth0 = true;
            }
          }
          k++;
        }

        if (depth === 0) {
          const inner = s.substring(i + 1, k);
          const transformedInner = transform(inner);
          if (!isFuncCall && hasCommaAtDepth0) {
            let clean = transformedInner.trim();
            if (clean.endsWith(',')) clean = clean.slice(0, -1).trim();
            res += '[' + clean + ']';
          } else {
            res += '(' + transformedInner + ')';
          }
          i = k + 1;
          continue;
        }
      }
      res += c;
      i++;
    }
    return res;
  }

  return transform(line);
}

/**
 * 安全剔除 Python 行尾注释 (严格忽略字符串内部的 '#' 字符)
 */
function stripPythonComment(line) {
  let inSingle = false;
  let inDouble = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === "'" && !inDouble && (i === 0 || line[i - 1] !== '\\')) {
      inSingle = !inSingle;
    } else if (c === '"' && !inSingle && (i === 0 || line[i - 1] !== '\\')) {
      inDouble = !inDouble;
    } else if (c === '#' && !inSingle && !inDouble) {
      return line.substring(0, i);
    }
  }
  return line;
}

/**
 * 合并跨行的未闭合圆括号、方括号或花括号行 (Python 隐式行延续机制)
 */
function joinContinuationLines(rawLines) {
  const joined = [];
  let buffer = '';
  let parenDepth = 0;
  let backslashCont = false;
  let indent = '';

  for (let i = 0; i < rawLines.length; i++) {
    const l = rawLines[i];
    const code = stripPythonComment(l);
    let trimmed = code.trim();
    if (!trimmed && parenDepth === 0 && !backslashCont) continue;

    const hasTrailingBackslash = trimmed.endsWith('\\');
    if (hasTrailingBackslash) {
      trimmed = trimmed.slice(0, -1).trimEnd();
    }

    if (parenDepth === 0 && !backslashCont) {
      const match = code.match(/^[ \t]*/);
      indent = match ? match[0] : '';
      buffer = trimmed;
    } else {
      buffer += (trimmed.startsWith('.') ? '' : ' ') + trimmed;
    }

    let inS = false;
    let inD = false;
    for (let j = 0; j < trimmed.length; j++) {
      const c = trimmed[j];
      if (c === "'" && !inD && (j === 0 || trimmed[j - 1] !== '\\')) inS = !inS;
      else if (c === '"' && !inS && (j === 0 || trimmed[j - 1] !== '\\')) inD = !inD;
      else if (!inS && !inD) {
        if (c === '(' || c === '[' || c === '{') parenDepth++;
        else if (c === ')' || c === ']' || c === '}') {
          if (parenDepth > 0) parenDepth--;
        }
      }
    }

    backslashCont = hasTrailingBackslash;
    if (parenDepth === 0 && !backslashCont) {
      joined.push(indent + buffer);
      buffer = '';
    }
  }

  if (buffer) {
    joined.push(indent + buffer);
  }
  return joined;
}

/**
 * 针对 Plant 3D 构件代码的 Python 到 JavaScript 转译器
 */
export function transpilePythonToJs(pyCode) {
  const declaredVars = new Set();
  const meta = extractScriptMetadata(pyCode);
  for (let p of meta.params) {
    declaredVars.add(p.name);
  }

  // 预置常见构件辅助函数与公共变量声明
  ['CSGR000_util', 'CSGR000', '_exc_stk', 'kw', '__kwargs'].forEach(v => declaredVars.add(v));

  // 预处理：剥离单行/多行 Python 文档字符串（"""...""" / '''...''' / u"""..."""）
  const cleanedPyCode = pyCode
    .replace(/^[ \t]*[uUrRbB]?(?:"""[\s\S]*?"""|'''[\s\S]*?''')[ \t]*$/gm, '')
    .replace(/\b[uU](?=["'])/g, '');

  const rawLines = cleanedPyCode.split(/\r?\n/);
  const joinedLines = joinContinuationLines(rawLines);
  let functionName = meta.functionName || 'PLANT_COMPONENT';

  // 1. 保留顶层常量字典、辅助函数及主函数（过滤头部导包/try/except/装饰器）
  let hasDef = false;
  const lines = [];

  for (let i = 0; i < joinedLines.length; i++) {
    const l = joinedLines[i];
    const trimmed = l.trim();
    if (!trimmed) continue;
    if (trimmed.startsWith('def ')) hasDef = true;
    lines.push(l);
  }

  if (!hasDef) {
    return {
      jsCode: `function ${functionName}(s, __kwargs = {}) { return null; }`,
      functionName
    };
  }

  const jsLines = [];
  const indentStack = [0];

  jsLines.push('// --- 自动转译生成的 JavaScript 执行函数 ---');

  for (let i = 0; i < lines.length; i++) {
    let line = lines[i];

    let codePart = stripPythonComment(line);

    const trimmed = codePart.trim();
    if (!trimmed) continue;
    if (trimmed.startsWith('@')) continue;
    const indentMatch = codePart.match(/^([ \t]*)/);
    const indentLevel = indentMatch ? indentMatch[1].replace(/\t/g, '    ').length : 0;

    const mathAliasMatch = trimmed.match(/^import\s+math\s+as\s+([A-Za-z_][A-Za-z0-9_]*)$/);
    if (!mathAliasMatch && (trimmed.startsWith('from ') || trimmed.startsWith('import '))) continue;
    if (trimmed.startsWith('reload(sys)') || trimmed.startsWith('sys.setdefaultencoding')) continue;
    if (trimmed === 'pass') continue;

    const isElse = trimmed === 'else:' || trimmed.startsWith('else:');
    const isElif = (trimmed.startsWith('elif ') && trimmed.endsWith(':')) || trimmed.startsWith('elif ');

    while (indentStack.length > 1 && indentLevel < indentStack[indentStack.length - 1]) {
      indentStack.pop();
      jsLines.push(' '.repeat(indentStack[indentStack.length - 1]) + '}');
    }

    if (mathAliasMatch) {
      const alias = safeJsIdent(mathAliasMatch[1]);
      declaredVars.add(alias);
      jsLines.push(' '.repeat(indentLevel) + `var ${alias} = __pyMath;`);
      continue;
    }

    const anyDefMatch = trimmed.match(/^def\s+([A-Za-z0-9_]+)\s*\(([\s\S]*?)\)\s*:/);
    if (anyDefMatch) {
      const defName = anyDefMatch[1];
      const rawArgs = anyDefMatch[2];
      const isEntry = defName === functionName || (!meta.functionName && /^\s*s\b/.test(rawArgs));
      const kwMatch = rawArgs.match(/\*\*([A-Za-z_][A-Za-z0-9_]*)/);
      const kwVarName = kwMatch ? safeJsIdent(kwMatch[1]) : null;
      if (isEntry) {
        functionName = defName;
        indentStack.push(indentLevel + 4);
        jsLines.push(' '.repeat(indentLevel) + `function ${defName}(s, __kwargs = {}) {`);

        for (let p of meta.params) {
          const safeName = safeJsIdent(p.name);
          declaredVars.add(safeName);
          if (p.type === 'number') {
            jsLines.push(' '.repeat(indentLevel + 2) + `let ${safeName} = __kwargs[${JSON.stringify(p.name)}] !== undefined ? Number(__kwargs[${JSON.stringify(p.name)}]) : ${p.defaultValue};`);
          } else {
            jsLines.push(' '.repeat(indentLevel + 2) + `let ${safeName} = __kwargs[${JSON.stringify(p.name)}] !== undefined ? String(__kwargs[${JSON.stringify(p.name)}]) : ${JSON.stringify(p.defaultValue)};`);
          }
        }
        // 绑定入口函数的 **kw / **kwargs 关键字参数字典，避免 kw.get(...) 报 ReferenceError
        if (kwVarName && !meta.params.some(p => safeJsIdent(p.name) === kwVarName)) {
          declaredVars.add(kwVarName);
          jsLines.push(' '.repeat(indentLevel + 2) + `let ${kwVarName} = __kwargs;`);
        }
      } else {
        // 辅助函数（顶层或嵌套 def _helper(...)）
        const safeDefName = safeJsIdent(defName);
        const jsParams = [];
        for (let tok of rawArgs.split(',')) {
          tok = tok.trim();
          if (!tok || tok.startsWith('*')) continue;
          const eq = tok.indexOf('=');
          if (eq !== -1) {
            const pName = safeJsIdent(tok.substring(0, eq).trim());
            const pDef = convertPythonMathAndTypes(convertTuplesToArrays(renameJsReservedIdents(tok.substring(eq + 1).trim())));
            declaredVars.add(pName);
            jsParams.push(`${pName} = ${pDef}`);
          } else {
            const pName = safeJsIdent(tok);
            declaredVars.add(pName);
            jsParams.push(pName);
          }
        }
        declaredVars.add(safeDefName);
        indentStack.push(indentLevel + 4);
        jsLines.push(' '.repeat(indentLevel) + `function ${safeDefName}(${jsParams.join(', ')}) {`);
      }
      continue;
    }

    // try / except / finally 语句支持
    if (trimmed === 'try:') {
      jsLines.push(' '.repeat(indentLevel) + 'try {');
      indentStack.push(indentLevel + 4);
      continue;
    }
    if (/^except\b.*:$/.test(trimmed)) {
      if (jsLines.length > 0 && jsLines[jsLines.length - 1].trim() === '}') {
        jsLines.pop();
      }
      const asMatch = trimmed.match(/\bas\s+([A-Za-z_][A-Za-z0-9_]*)\s*:$/);
      const catchVar = asMatch ? safeJsIdent(asMatch[1]) : '__pyErr';
      if (asMatch) declaredVars.add(catchVar);
      jsLines.push(' '.repeat(indentLevel) + `} catch (${catchVar}) {`);
      indentStack.push(indentLevel + 4);
      continue;
    }
    if (trimmed === 'finally:') {
      if (jsLines.length > 0 && jsLines[jsLines.length - 1].trim() === '}') {
        jsLines.pop();
      }
      jsLines.push(' '.repeat(indentLevel) + '} finally {');
      indentStack.push(indentLevel + 4);
      continue;
    }

    // while 循环语句支持
    if (trimmed.startsWith('while ') && trimmed.endsWith(':')) {
      const cond = trimmed.substring(6, trimmed.length - 1).trim();
      jsLines.push(' '.repeat(indentLevel) + `while (${convertPythonCondition(cond)}) {`);
      indentStack.push(indentLevel + 4);
      continue;
    }

    // 单行 if 语句: if COND: STMT
    const singleIfMatch = trimmed.match(/^if\s+(.*?)\s*:\s*(.+)$/);
    if (singleIfMatch && !trimmed.endsWith(':')) {
      const cond = singleIfMatch[1].trim();
      const body = processStatement(singleIfMatch[2].trim(), declaredVars);
      jsLines.push(' '.repeat(indentLevel) + `if (${convertPythonCondition(cond)}) { ${body} }`);
      continue;
    }

    if (trimmed.startsWith('if ') && trimmed.endsWith(':')) {
      const cond = trimmed.substring(3, trimmed.length - 1).trim();
      jsLines.push(' '.repeat(indentLevel) + `if (${convertPythonCondition(cond)}) {`);
      indentStack.push(indentLevel + 4);
      continue;
    } else if (isElif) {
      if (jsLines.length > 0 && jsLines[jsLines.length - 1].trim() === '}') {
        jsLines.pop();
      }
      const colonIdx = trimmed.indexOf(':');
      const cond = trimmed.substring(5, colonIdx !== -1 ? colonIdx : trimmed.length).trim();
      const rest = colonIdx !== -1 ? trimmed.substring(colonIdx + 1).trim() : '';
      if (rest) {
        const body = processStatement(rest, declaredVars);
        jsLines.push(' '.repeat(indentLevel) + `} else if (${convertPythonCondition(cond)}) { ${body} }`);
      } else {
        jsLines.push(' '.repeat(indentLevel) + `} else if (${convertPythonCondition(cond)}) {`);
        indentStack.push(indentLevel + 4);
      }
      continue;
    } else if (isElse) {
      if (jsLines.length > 0 && jsLines[jsLines.length - 1].trim() === '}') {
        jsLines.pop();
      }
      const rest = trimmed.substring(5).trim();
      if (rest) {
        const body = processStatement(rest, declaredVars);
        jsLines.push(' '.repeat(indentLevel) + `} else { ${body} }`);
      } else {
        jsLines.push(' '.repeat(indentLevel) + `} else {`);
        indentStack.push(indentLevel + 4);
      }
      continue;
    }

    // 支持单行 for 语句: for half in halves:half.setColor(252)
    if (trimmed.startsWith('for ')) {
      const colonPos = findTopLevelColon(trimmed);
      if (colonPos !== -1 && colonPos < trimmed.length - 1) {
        const header = trimmed.slice(0, colonPos).trim();
        const bodyStr = trimmed.slice(colonPos + 1).trim();
        const singleForMatch = header.match(/^for\s+([A-Za-z0-9_,\s]+)\s+in\s+([\s\S]+)$/);
        if (singleForMatch && bodyStr) {
          const loopVars = singleForMatch[1].split(',').map(v => safeJsIdent(v.trim())).filter(Boolean);
          let iterable = singleForMatch[2].trim();
          iterable = renameJsReservedIdents(iterable);
          iterable = convertTuplesToArrays(iterable);
          iterable = convertPythonMathAndTypes(iterable);
          if (iterable.startsWith('(') && iterable.endsWith(')')) {
            let clean = iterable.slice(1, -1).trim();
            if (clean.endsWith(',')) clean = clean.slice(0, -1).trim();
            iterable = '[' + clean + ']';
          }
          loopVars.forEach(v => declaredVars.add(v));
          const body = processStatement(bodyStr, declaredVars);
          const loopTarget = loopVars.length > 1 ? `[${loopVars.join(', ')}]` : loopVars[0];
          jsLines.push(' '.repeat(indentLevel) + `for (let ${loopTarget} of ${iterable}) { ${body} }`);
          continue;
        }
      }
    }

    // 支持单变量与解构元组循环: for x in ... / for sx, sy in ...
    const forMatch = trimmed.match(/^for\s+([A-Za-z0-9_,\s]+)\s+in\s+(.*?)\s*:$/);
    if (forMatch) {
      const loopVars = forMatch[1].split(',').map(v => safeJsIdent(v.trim())).filter(Boolean);
      let iterable = forMatch[2].trim();
      iterable = renameJsReservedIdents(iterable);
      iterable = convertTuplesToArrays(iterable);
      iterable = convertPythonMathAndTypes(iterable);
      if (iterable.startsWith('(') && iterable.endsWith(')')) {
        let clean = iterable.slice(1, -1).trim();
        if (clean.endsWith(',')) clean = clean.slice(0, -1).trim();
        iterable = '[' + clean + ']';
      }
      if (loopVars.length > 1) {
        jsLines.push(' '.repeat(indentLevel) + `for (let [${loopVars.join(', ')}] of ${iterable}) {`);
      } else {
        jsLines.push(' '.repeat(indentLevel) + `for (let ${loopVars[0]} of ${iterable}) {`);
      }
      loopVars.forEach(v => declaredVars.add(v));
      indentStack.push(indentLevel + 4);
      continue;
    }

    const statement = processStatement(trimmed, declaredVars);
    jsLines.push(' '.repeat(indentLevel) + statement);
  }

  while (indentStack.length > 1) {
    indentStack.pop();
    jsLines.push(' '.repeat(indentStack[indentStack.length - 1]) + '}');
  }

  return {
    jsCode: jsLines.join('\n'),
    functionName
  };
}

/**
 * 转换普通 Python 语句（支持分号分隔多语句、解构赋值与变量自动声明）
 */
function processStatement(stmtStr, declaredVars) {
  const subStatements = stmtStr.split(';').map(s => s.trim()).filter(Boolean);
  const converted = subStatements.map(stmt => {
    let s = convertKwargsInLine(stmt);
    s = renameJsReservedIdents(s);
    s = convertTuplesToArrays(s);
    s = convertPythonTernary(s);
    s = convertPythonMathAndTypes(s);

    // Python raise 语句 -> JS throw
    const raiseMatch = s.match(/^raise(?:\s+([\s\S]+))?$/);
    if (raiseMatch) {
      const body = (raiseMatch[1] || '').trim();
      if (!body) {
        return 'throw (typeof __pyErr !== "undefined" ? __pyErr : new Error("Re-raised exception"))';
      }
      if (hasOuterComma(body)) {
        return `throw __pyRaise(${body})`;
      }
      return `throw __pyRaise(${body})`;
    }

    const unpackMatch = s.match(/^([A-Za-z0-9_]+(?:\s*,\s*[A-Za-z0-9_]+)+)\s*=\s*(.*)$/);
    if (unpackMatch) {
      const vars = unpackMatch[1].split(',').map(v => v.trim());
      const expr = unpackMatch[2].trim();
      const undeclared = vars.filter(v => !declaredVars.has(v));
      undeclared.forEach(v => declaredVars.add(v));
      const varPrefix = undeclared.length > 0 ? `var ${undeclared.join(', ')}; ` : '';
      // A pair of calls (cos(a), sin(a)) and a single call f(a, b)
      // differ only in whether a comma occurs at the outermost level.
      const wrappedExpr = hasOuterComma(expr) ? `[${expr}]` : expr;
      return `${varPrefix}[${vars.join(', ')}] = ${wrappedExpr}`;
    }

    // Python 多值元组 return a, b, c -> return [a, b, c]
    const retTupleMatch = s.match(/^return\s+(.+)$/);
    if (retTupleMatch) {
      const retBody = retTupleMatch[1].trim();
      if (!retBody.startsWith('[') && !retBody.startsWith('{')) {
        if (hasOuterComma(retBody)) {
          return `return [${retBody}]`;
        }
      }
    }

    const assignMatch = s.match(/^([A-Za-z0-9_]+)\s*=\s*(.*)$/);
    if (assignMatch) {
      const varName = assignMatch[1];
      if (!declaredVars.has(varName) && !s.startsWith('let ') && !s.startsWith('const ') && !s.startsWith('var ')) {
        declaredVars.add(varName);
        return 'var ' + s;
      }
    }
    return s;
  });

  let res = converted.join('; ');
  if (!res.endsWith(';') && !res.endsWith('{') && !res.endsWith('}')) {
    res += ';';
  }
  return res;
}

function convertPythonCondition(cond) {
  let c = renameJsReservedIdents(cond);
  c = convertTuplesToArrays(c);
  c = c.replace(/\bis\s+not\s+None\b/g, '!== null');
  c = c.replace(/\bis\s+None\b/g, '=== null');
  c = c.replace(/\bis\s+not\b/g, '!==');
  c = c.replace(/\bis\b/g, '===');
  // Python 成员判断: x not in col / x in col
  c = c.replace(/\b([A-Za-z0-9_.]+)\s+not\s+in\s+([A-Za-z0-9_.]+|\[[^\]]+\])/g, '(!__pyIn($1, $2))');
  c = c.replace(/\b([A-Za-z0-9_.]+)\s+in\s+([A-Za-z0-9_.]+|\[[^\]]+\])/g, '__pyIn($1, $2)');
  c = c.replace(/\band\b/g, '&&');
  c = c.replace(/\bor\b/g, '||');
  c = c.replace(/\bnot\b/g, '!');
  c = c.replace(/\bTrue\b/g, 'true');
  c = c.replace(/\bFalse\b/g, 'false');
  c = c.replace(/\bNone\b/g, 'null');
  c = convertPythonMathAndTypes(c);
  return c;
}

function convertPythonMathAndTypes(str) {
  let s = str;
  s = s.replace(/\bmath\.([A-Za-z0-9_]+)/g, '$1');

  // Python 整除 a // b -> Math.floor((a) / (b))
  s = s.replace(/([A-Za-z0-9_.)\]]+)\s*\/\/\s*([A-Za-z0-9_.(\[]+)/g, 'Math.floor(($1) / ($2))');
  // Python 切片 arr[a:b] / arr[a:] / arr[:b]
  s = s.replace(/([A-Za-z0-9_.)\]]+)\[\s*([^:\]]*)\s*:\s*([^:\]]*)\s*\]/g, (_m, arr, a, b) => {
    const start = a.trim() || '0';
    return b.trim() ? `${arr}.slice(${start}, ${b.trim()})` : `${arr}.slice(${start})`;
  });
  // Python 负下标 arr[-1] -> arr.at(-1)
  s = s.replace(/([A-Za-z0-9_.)\]]+)\[\s*(-\d+)\s*\]/g, '$1.at($2)');
  // Python 列表与字典方法映射
  s = rewriteMethodCall(s, 'append', null, 'push');
  s = rewriteMethodCall(s, 'extend', '__pyExtend');
  s = rewriteMethodCall(s, 'insert', '__pyInsert');
  s = rewriteMethodCall(s, 'remove', '__pyRemove');
  s = rewriteMethodCall(s, 'clear', '__pyClear');
  s = rewriteMethodCall(s, 'pop', '__pyPop');
  s = rewriteMethodCall(s, 'index', '__pyIndex');
  s = rewriteMethodCall(s, 'items', '__pyItems');
  s = rewriteMethodCall(s, 'values', '__pyValues');
  s = rewriteMethodCall(s, 'keys', '__pyKeys');
  s = rewriteMethodCall(s, 'get', '__pyGet');
  // Python 字符串 % 格式化: "..." % args -> __pyFormat("...", args)
  s = convertPythonStringFormat(s);

  s = s.replace(/(?<!\.)\bfloat\s*\(/g, 'Number(');
  s = s.replace(/(?<!\.)\bint\s*\(/g, 'Math.trunc(');
  s = s.replace(/(?<!\.)\bstr\s*\(/g, 'String(');

  s = s.replace(/(?<!\.)\bmax\s*\(/g, 'Math.max(');
  s = s.replace(/(?<!\.)\bmin\s*\(/g, 'Math.min(');
  s = s.replace(/(?<!\.)\babs\s*\(/g, 'Math.abs(');
  s = s.replace(/(?<!\.)\bsqrt\s*\(/g, 'Math.sqrt(');
  s = s.replace(/(?<!\.)\bsin\s*\(/g, 'Math.sin(');
  s = s.replace(/(?<!\.)\bcos\s*\(/g, 'Math.cos(');
  s = s.replace(/(?<!\.)\btan\s*\(/g, 'Math.tan(');
  s = s.replace(/(?<!\.)\bradians\s*\(/g, 'toRadians(');
  s = s.replace(/(?<!\.)\bdegrees\s*\(/g, 'toDegrees(');
  s = s.replace(/(?<!\.)\bpi\b/g, 'Math.PI');

  s = s.replace(/\bis\s+not\s+None\b/g, '!== null');
  s = s.replace(/\bis\s+None\b/g, '=== null');
  s = s.replace(/\bis\s+not\b/g, '!==');
  s = s.replace(/\bis\b/g, '===');
  s = s.replace(/\band\b/g, '&&');
  s = s.replace(/\bor\b/g, '||');
  s = s.replace(/\bnot\b/g, '!');

  s = s.replace(/\bTrue\b/g, 'true');
  s = s.replace(/\bFalse\b/g, 'false');
  s = s.replace(/\bNone\b/g, 'null');

  return s;
}

const declaredVars = new Set();
function ensureVarDeclarations(line) {
  const subStatements = line.split(';').map(s => s.trim()).filter(Boolean);
  const transformed = subStatements.map(stmt => {
    const unpackMatch = stmt.match(/^([A-Za-z0-9_]+(?:\s*,\s*[A-Za-z0-9_]+)+)\s*=\s*(.*)$/);
    if (unpackMatch) {
      const vars = unpackMatch[1].split(',').map(v => v.trim());
      const expr = unpackMatch[2].trim();
      const needsLet = vars.some(v => !declaredVars.has(v));
      vars.forEach(v => declaredVars.add(v));
      return (needsLet ? 'let ' : '') + `[${vars.join(', ')}] = [${expr}]`;
    }

    const assignMatch = stmt.match(/^([A-Za-z0-9_]+)\s*=\s*(.*)$/);
    if (assignMatch) {
      const varName = assignMatch[1];
      const expr = assignMatch[2];
      if (!declaredVars.has(varName) && !stmt.startsWith('let ') && !stmt.startsWith('const ') && !stmt.startsWith('var ')) {
        declaredVars.add(varName);
        return `let ${varName} = ${expr}`;
      }
    }
    return stmt;
  });
  return transformed.join('; ');
}

/**
 * 执行 Plant 3D 构件代码并在传入的 kernel 上构建实体
 */
export async function runPlant3dScript(pyCode, params = {}, kernel) {
  declaredVars.clear();
  const startTime = performance.now();

  const meta = extractScriptMetadata(pyCode);
  const decorators = pyCode.match(/@activate\s*\((?:[^()"']|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')*\)/g) || [];
  if (decorators.some(d => /[(,]\s*Tooltip\s*=/.test(d.replace(/"[^"]*"|'[^']*'/g, '')))) {
    throw new TypeError("@activate: unexpected keyword 'Tooltip'. Use TooltipShort or TooltipLong.");
  }
  const { jsCode, functionName } = transpilePythonToJs(pyCode);

  const session = new kernel.ManifoldSession();

  const sandboxContext = {
    hasattr: (obj, name) => obj != null && name in Object(obj),
    s: session,
    BOX: (s, ...a) => kernel.BOX(s, ...a),
    CYLINDER: (s, ...a) => kernel.CYLINDER(s, ...a),
    CONE: (s, ...a) => kernel.CONE(s, ...a),
    TORUS: (s, ...a) => kernel.TORUS(s, ...a),
    ARC3D: (s, ...a) => kernel.ARC3D(s, ...a),
    ARC3D2: (s, ...a) => kernel.ARC3D2(s, ...a),
    ARC3DS: (s, ...a) => kernel.ARC3DS(s, ...a),
    SPHERE: (s, ...a) => kernel.SPHERE(s, ...a),
    HALFSPHERE: (s, ...a) => kernel.HALFSPHERE(s, ...a),
    ELLIPSOIDHEAD: (s, ...a) => kernel.ELLIPSOIDHEAD(s, ...a),
    CORNERBOX: (s, ...a) => kernel.CORNERBOX(s, ...a),
    NUT_BOLT_HEAD_6_001: (s, ...a) => kernel.NUT_BOLT_HEAD_6_001(s, ...a),
    PYRAMID: (s, ...a) => kernel.PYRAMID(s, ...a),
    CSTE_L: (s, ...a) => kernel.CSTE_L(s, ...a),
    CSTE_U: (s, ...a) => kernel.CSTE_U(s, ...a),
    ROUNDRECT: (s, ...a) => kernel.ROUNDRECT(s, ...a),
    ELLIPSE: (s, ...a) => kernel.ELLIPSE(s, ...a),
    LOFT: (s, ...a) => kernel.LOFT(s, ...a),
    ELLIPSOIDHEAD2: (s, ...a) => kernel.ELLIPSOIDHEAD2(s, ...a),
    TORISPHERICHEAD: (s, ...a) => kernel.TORISPHERICHEAD(s, ...a),
    TORISPHERICHEAD2: (s, ...a) => kernel.TORISPHERICHEAD2(s, ...a),
    TORISPHERICHEADH: (s, ...a) => kernel.TORISPHERICHEADH(s, ...a),
    SPHERESEGMENT: (s, ...a) => kernel.SPHERESEGMENT(s, ...a),
    ELLIPSOIDSEGMENT: (s, ...a) => kernel.ELLIPSOIDSEGMENT(s, ...a),
    PIPE: (s, ...a) => kernel.PIPE(s, ...a),
    CON_OF: (s, ...a) => kernel.CON_OF(s, ...a),
    CON_OM: (s, ...a) => kernel.CON_OM(s, ...a),
    CON_MJ: (s, ...a) => kernel.CON_MJ(s, ...a),
    CON_PL: (s, ...a) => kernel.CON_PL(s, ...a),
    CSTE_H: (s, ...a) => kernel.CSTE_H(s, ...a),
    CSTE_I: (s, ...a) => kernel.CSTE_I(s, ...a),
    CSTE_T: (s, ...a) => kernel.CSTE_T(s, ...a),
    CSTE_C: (s, ...a) => kernel.CSTE_C(s, ...a),
    CSTE_O: (s, ...a) => kernel.CSTE_O(s, ...a),
    CSTE_R: (s, ...a) => kernel.CSTE_R(s, ...a),
    CSTE_F: (s, ...a) => kernel.CSTE_F(s, ...a),
    CSTE_Z: (s, ...a) => kernel.CSTE_Z(s, ...a),
    CSTE_RECT: (s, ...a) => kernel.CSTE_RECT(s, ...a),
    CSTE_CIRC: (s, ...a) => kernel.CSTE_CIRC(s, ...a),
    CADAPT_SQ2RO: (s, ...a) => kernel.CADAPT_SQ2RO(s, ...a),
    CADAPT_SQ2SQ: (s, ...a) => kernel.CADAPT_SQ2SQ(s, ...a),
    CNUT6_001: (s, ...a) => kernel.CNUT6_001(s, ...a),
    CBOLT6_001: (s, ...a) => kernel.CBOLT6_001(s, ...a),
    CBOLT_001: (s, ...a) => kernel.CBOLT_001(s, ...a),
    NUT: (s, ...a) => kernel.NUT(s, ...a),
    BOLT: (s, ...a) => kernel.BOLT(s, ...a),
    len: x => (x ? (x.length !== undefined ? x.length : (x.size !== undefined ? x.size : Object.keys(x).length)) : 0),
    areEqual: (a, b, tol = 1e-4) => Math.abs(Number(a) - Number(b)) <= tol,
    asRadiants: toRadians,
    asDegrees: toDegrees,
    mcPi: Math.PI,
    atan2: Math.atan2,
    asin: Math.asin,
    acos: Math.acos,
    atan: Math.atan,
    hypot: Math.hypot,
    floor: Math.floor,
    ceil: Math.ceil,
    pow: Math.pow,
    exp: Math.exp,
    log: Math.log,
    round: (x, n = 0) => (n ? Number(Number(x).toFixed(n)) : Math.round(Number(x))),
    enumerate: (arr, start = 0) => Array.from(arr || [], (v, idx) => [idx + start, v]),
    zip: (...arrs) => {
      const minLen = arrs.length ? Math.min(...arrs.map(a => (a ? a.length : 0))) : 0;
      const out = [];
      for (let i = 0; i < minLen; i++) out.push(arrs.map(a => a[i]));
      return out;
    },
    sorted: arr => [...(arr || [])].sort((a, b) => (typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b)))),
    sum: arr => (arr || []).reduce((acc, v) => acc + Number(v), 0),
    bool: Boolean,
    list: x => Array.from(x || []),
    tuple: x => Array.from(x || []),
    __pyIn: (x, col) => {
      if (col == null) return false;
      if (Array.isArray(col) || typeof col === 'string') return col.includes(x);
      return Object.prototype.hasOwnProperty.call(col, x) || Object.prototype.hasOwnProperty.call(col, String(x));
    },
    __pyKeys: obj => {
      if (!obj || typeof obj !== 'object') return [];
      const ks = Object.keys(obj);
      return ks.length > 0 && ks.every(k => /^-?\d+(\.\d+)?$/.test(k)) ? ks.map(Number) : ks;
    },
    __pyValues: obj => (!obj || typeof obj !== 'object') ? [] : Object.values(obj),
    __pyItems: obj => {
      if (!obj || typeof obj !== 'object') return [];
      const entries = Object.entries(obj);
      const allNum = entries.length > 0 && entries.every(([k]) => /^-?\d+(\.\d+)?$/.test(k));
      return allNum ? entries.map(([k, v]) => [Number(k), v]) : entries;
    },
    __pyGet: (obj, key, def = null) => {
      if (!obj || typeof obj !== 'object') return def;
      if (Object.prototype.hasOwnProperty.call(obj, key)) return obj[key];
      if (Object.prototype.hasOwnProperty.call(obj, String(key))) return obj[String(key)];
      return def;
    },
    __pyExtend: (arr, items) => {
      if (Array.isArray(arr) && items) arr.push(...items);
      return arr;
    },
    __pyInsert: (arr, idx, val) => {
      if (Array.isArray(arr)) {
        const i = idx < 0 ? Math.max(0, arr.length + idx) : idx;
        arr.splice(i, 0, val);
      }
    },
    __pyRemove: (arr, val) => {
      if (Array.isArray(arr)) {
        const i = arr.indexOf(val);
        if (i !== -1) arr.splice(i, 1);
      }
    },
    __pyClear: obj => {
      if (Array.isArray(obj)) obj.length = 0;
      else if (obj && typeof obj === 'object') {
        for (const k of Object.keys(obj)) delete obj[k];
      }
    },
    __pyPop: (obj, ...args) => {
      if (Array.isArray(obj)) {
        if (args.length === 0) return obj.pop();
        const raw = Number(args[0]);
        const i = raw < 0 ? obj.length + raw : raw;
        return obj.splice(i, 1)[0];
      }
      if (obj && typeof obj === 'object' && args.length >= 1) {
        const k = args[0];
        const key = Object.prototype.hasOwnProperty.call(obj, k) ? k : String(k);
        if (Object.prototype.hasOwnProperty.call(obj, key)) {
          const v = obj[key];
          delete obj[key];
          return v;
        }
        return args.length >= 2 ? args[1] : undefined;
      }
      return undefined;
    },
    __pyIndex: (obj, val) => {
      if (Array.isArray(obj) || typeof obj === 'string') {
        const idx = obj.indexOf(val);
        if (idx === -1) {
          const e = new Error(`${val} is not in list`);
          e.name = 'ValueError';
          throw e;
        }
        return idx;
      }
      return -1;
    },
    __pyFormat: (fmt, args) => {
      const list = Array.isArray(args) ? args : [args];
      let idx = 0;
      return String(fmt).replace(/%(?:\(([^)]+)\))?([-+#0 ]*)(\d*)(?:\.(\d+))?([diouxXeEfFgGcrs%])/g,
        (match, key, _flags, _width, prec, spec) => {
          if (spec === '%') return '%';
          const val = key !== undefined && args && typeof args === 'object' && !Array.isArray(args)
            ? args[key]
            : list[idx++];
          if (spec === 's' || spec === 'r' || spec === 'c') {
            if (spec === 'c' && typeof val === 'number') return String.fromCharCode(val);
            return Array.isArray(val) ? `[${val.join(', ')}]` : String(val);
          }
          const num = Number(val);
          if (spec === 'd' || spec === 'i' || spec === 'u') return String(Math.trunc(num));
          if (spec === 'f' || spec === 'F') return prec !== undefined ? num.toFixed(Number(prec)) : num.toFixed(6);
          if (spec === 'e' || spec === 'E') {
            const out = prec !== undefined ? num.toExponential(Number(prec)) : num.toExponential(6);
            return spec === 'E' ? out.toUpperCase() : out;
          }
          if (spec === 'g' || spec === 'G') {
            const out = prec !== undefined ? Number(num.toPrecision(Math.max(1, Number(prec)))).toString() : String(num);
            return spec === 'G' ? out.toUpperCase() : out;
          }
          if (spec === 'x' || spec === 'X') {
            const out = Math.trunc(num).toString(16);
            return spec === 'X' ? out.toUpperCase() : out;
          }
          if (spec === 'o') return Math.trunc(num).toString(8);
          return match;
        });
    },
    __pyRaise: (errOrCtor, msg) => {
      if (errOrCtor instanceof Error) return errOrCtor;
      if (typeof errOrCtor === 'function') return errOrCtor(msg);
      return new Error(msg !== undefined ? `${errOrCtor}: ${msg}` : String(errOrCtor));
    },
    Exception: (msg = '') => { const e = new Error(String(msg)); e.name = 'Exception'; return e; },
    ValueError: (msg = '') => { const e = new Error(String(msg)); e.name = 'ValueError'; return e; },
    TypeError: (msg = '') => { const e = new TypeError(String(msg)); return e; },
    KeyError: (msg = '') => { const e = new Error(String(msg)); e.name = 'KeyError'; return e; },
    IndexError: (msg = '') => { const e = new Error(String(msg)); e.name = 'IndexError'; return e; },
    RuntimeError: (msg = '') => { const e = new Error(String(msg)); e.name = 'RuntimeError'; return e; },
    ZeroDivisionError: (msg = '') => { const e = new Error(String(msg)); e.name = 'ZeroDivisionError'; return e; },
    AttributeError: (msg = '') => { const e = new Error(String(msg)); e.name = 'AttributeError'; return e; },
    NotImplementedError: (msg = '') => { const e = new Error(String(msg)); e.name = 'NotImplementedError'; return e; },
    AssertionError: (msg = '') => { const e = new Error(String(msg)); e.name = 'AssertionError'; return e; },
    __pyMath: {
      pi: Math.PI,
      e: Math.E,
      sin: Math.sin,
      cos: Math.cos,
      tan: Math.tan,
      asin: Math.asin,
      acos: Math.acos,
      atan: Math.atan,
      atan2: Math.atan2,
      sqrt: Math.sqrt,
      hypot: Math.hypot,
      floor: Math.floor,
      ceil: Math.ceil,
      fabs: Math.abs,
      pow: Math.pow,
      exp: Math.exp,
      log: Math.log,
      radians: toRadians,
      degrees: toDegrees
    },
    print: () => {},
    toRadians,
    toDegrees,
    range,
    Math,
    Number,
    String
  };

  const finalParams = {};
  for (let p of meta.params) {
    finalParams[p.name] = p.defaultValue;
  }
  Object.assign(finalParams, params);

  const fnFactory = new Function(
    ...Object.keys(sandboxContext),
    `
    ${jsCode}
    if (typeof ${functionName} === 'function') {
      return ${functionName}(s, ${JSON.stringify(finalParams)});
    }
    return null;
    `
  );

  const retBody = fnFactory(...Object.values(sandboxContext));
  // 按脚本 setColor 分组提取着色实体；无显式颜色时与旧逻辑一致（合并为单一实体）
  let coloredShapes = [];
  if (typeof session.getColoredShapes === 'function') {
    try {
      coloredShapes = session.getColoredShapes();
    } catch (_e) {
      coloredShapes = [];
    }
  }
  const mergedAll = coloredShapes.length === 1 ? coloredShapes[0].shape : null;
  const finalShape = mergedAll || session.getMergedShape() || (retBody && retBody.shape);
  if (coloredShapes.length === 0 && finalShape) {
    coloredShapes = [{ color: null, shape: finalShape }];
  } else if (coloredShapes.length === 1 && !coloredShapes[0].shape) {
    coloredShapes[0].shape = finalShape;
  }

  const executionTimeMs = Math.round(performance.now() - startTime);

  return {
    success: finalShape && !finalShape.IsNull(),
    session,
    shape: finalShape,
    coloredShapes,
    meta,
    finalParams,
    executionTimeMs
  };
}


function findTopLevelColon(expr) {
  let depth = 0, quote = '';
  for (let i = 0; i < expr.length; i++) {
    const ch = expr[i];
    if (quote) {
      if (ch === '\\') i++;
      else if (ch === quote) quote = '';
    } else if (ch === "'" || ch === '"') quote = ch;
    else if ('([{'.includes(ch)) depth++;
    else if (')]}'.includes(ch)) depth--;
    else if (ch === ':' && depth === 0) return i;
  }
  return -1;
}

function hasOuterComma(expr) {
  let depth = 0, quote = '';
  for (let i = 0; i < expr.length; i++) {
    const ch = expr[i];
    if (quote) {
      if (ch === '\\') i++;
      else if (ch === quote) quote = '';
    } else if (ch === "'" || ch === '"') quote = ch;
    else if ('([{'.includes(ch)) depth++;
    else if (')]}'.includes(ch)) depth--;
    else if (ch === ',' && depth === 0) return true;
  }
  return false;
}
