// test/visible_text.js — the text a script can show a person: its strings, template text and JSX text, each with its
// line. Code names and comments never appear (they aren't strings), so a word list can be checked against what people
// see, not against the code (TODO "An anti-glossary…", 2026-11-30). Used by test/visible_text.py.
//
// stdin: JSON [{name, code, line}] — `line` is the line the code starts on in its file (an inline <script> starts
// mid-page). stdout: JSON [{name, line, kind, text}]; a file that doesn't parse is reported as {name, error}.
'use strict';
const path = require('path');
const parserPath = require.resolve('@babel/parser', { paths: [path.join(__dirname, '..', 'tools', 'build')] });
const { parse } = require(parserPath);

function walk(node, visit) {
    if (!node || typeof node.type !== 'string') return;
    visit(node);
    for (const key of Object.keys(node)) {
        if (key === 'loc' || key === 'start' || key === 'end' || key === 'extra' || key === 'comments'
            || key === 'leadingComments' || key === 'trailingComments' || key === 'innerComments') continue;
        const v = node[key];
        if (Array.isArray(v)) v.forEach(c => walk(c, visit));
        else if (v && typeof v.type === 'string') walk(v, visit);
    }
}

let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', d => { input += d; });
process.stdin.on('end', () => {
    const out = [];
    for (const { name, code, line } of JSON.parse(input)) {
        let ast;
        try {
            ast = parse(code, { sourceType: 'script', plugins: ['jsx'], errorRecovery: false, startLine: line || 1 });
        } catch (e) {
            out.push({ name, error: String(e.message || e) });
            continue;
        }
        walk(ast.program, n => {
            if (n.type === 'StringLiteral') out.push({ name, line: n.loc.start.line, kind: 'string', text: n.value });
            else if (n.type === 'TemplateElement') {
                out.push({ name, line: n.loc.start.line, kind: 'template', text: n.value.cooked ?? n.value.raw });
            } else if (n.type === 'JSXText' && n.value.trim()) {
                out.push({ name, line: n.loc.start.line, kind: 'jsx', text: n.value.replace(/\s+/g, ' ').trim() });
            }
        });
    }
    process.stdout.write(JSON.stringify(out));
});
