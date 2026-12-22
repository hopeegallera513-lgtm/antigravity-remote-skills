#!/usr/bin/env node
import {copyFile,access} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const target=new URL('../mcp_config.json',import.meta.url);
try {await access(target);console.error('mcp_config.json already exists. Preserve it and review changes manually.');process.exitCode=1;}
catch(error){if(error.code!=='ENOENT')throw error;await copyFile(new URL('../config/mcp_config.sandbox.json',import.meta.url),target);console.log(`Sandbox configuration enabled in ${fileURLToPath(target)}. Revalidate and reinstall the plugin, then supply your token in Antigravity settings.`);}
