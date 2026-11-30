const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../terraform/modules/frontend/spa.js'),'utf8'),context);
const routes = ['/', '/login', '/auth/callback','/proposals','/proposals/new','/proposals/12345678-abcd-4abc-8abc-123456789012','/proposals/12345678-abcd-4abc-8abc-123456789012/'];
for (const uri of routes) {
  const request = {uri, method:'GET', querystring: {example:{value:'synthetic'}}};
  const result = context.handler({request});
  assert.equal(result.uri,'/index.html');
  assert.deepEqual(result.querystring,request.querystring);
}
const others = ['/missing.js','/releases/abc/main.js','/releases/abc/assets/no-extension','/unknown','/proposals/invalid','/api/proposals','/proposals/a.css','/manifests/abc.json'];
for (const uri of others) assert.equal(context.handler({request:{uri,method:'GET'}}).uri,uri);
assert.equal(context.handler({request:{uri:'/proposals',method:'POST'}}).uri,'/proposals');
console.log('16 routing cases passed; no AWS invocation.');
