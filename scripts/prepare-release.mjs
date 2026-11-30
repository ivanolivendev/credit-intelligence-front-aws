import { cp, mkdir, rm } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
const id=process.env.CI_RELEASE_ID;
if(!id || !/^[0-9a-f]{40}$/.test(id)) throw new Error('CI_RELEASE_ID must be a full commit SHA.');
const result=spawnSync(process.execPath,['node_modules/@angular/cli/bin/ng.js','build',`--deploy-url=/releases/${id}/`],{stdio:'inherit'});
if(result.status!==0)process.exit(result.status??1);
await rm('.ci-release/browser',{recursive:true,force:true});
await mkdir('.ci-release',{recursive:true});
await cp('dist/credit-intelligence-frontend/browser','.ci-release/browser',{recursive:true});
