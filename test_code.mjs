import assert from "node:assert/strict";
import{pieces,cantRun,reads,callable,example}from"./docs/test.js";
assert.deepEqual(pieces("hi\n```python\na=1\n```\nand\n```python\nb=2\n```"),{kind:"python",code:"a=1\n\nb=2\n"});
assert.equal(pieces("```css\na{}\n```"),null);assert.equal(pieces("no code"),null);assert.equal(pieces("```js\nf()\n```").kind,"js");
assert(cantRun("js","document.title")&&cantRun("js","import x from 'y'")&&!cantRun("js","const a=1")&&cantRun("python","x = input('n')")&&!cantRun("python","print(1)"));
assert.equal(reads("<script>let a=1</script>"),"");assert.match(reads("<script>let a=</script>"),/SyntaxError/);assert.equal(reads('<script type="module">import a from "b"</script>'),"");
assert.equal(callable("python","def a(x):\n  pass\ndef b(y):\n  pass"),"b");assert.equal(callable("js","const add = (a, b) => a+b"),"add");assert.equal(callable("js","function f(a){}"),"f");assert.equal(callable("python","x=1"),"");
assert.equal(example("python","add","```python\nprint(add(1, 2))\n```"),"print(add(1, 2))");assert.equal(example("python","add","import os"),"");assert.equal(example("js","f","console.log(f(1));"),"console.log(f(1))");assert.equal(example("python","add","add(1, 2)"),"print(add(1, 2))");assert.equal(example("python","add","print(add(...))"),"");
console.log("test.js ok");
