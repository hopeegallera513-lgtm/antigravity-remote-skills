#!/usr/bin/env node
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
const project=path.resolve(process.argv[2]||'.');
const output={node:process.version,project,cli:null,package:null,notes:[]};
try { const pkg=JSON.parse(await readFile(path.join(project,'package.json'),'utf8')); output.package={name:pkg.name,scripts:pkg.scripts||{},node:pkg.engines?.node,docusignSdk:pkg.dependencies?.['docusign-esign']||null}; }
catch(error) {output.notes.push(error.code==='ENOENT'?'No package.json; inspect the project stack.':'Could not parse package.json.');}
const cli=spawnSync('ds',['--version'],{encoding:'utf8',timeout:5000});
if(!cli.error&&cli.status===0) output.cli={available:true,version:cli.stdout.trim().slice(0,100)};
else output.cli={available:false};
if(Number(process.versions.node.split('.')[0])<22)output.notes.push('Reviewed Docusign CLI 1.3.1-rc requires Node >=22; CLI is optional for eSignature coding tasks.');
console.log(JSON.stringify(output,null,2));
