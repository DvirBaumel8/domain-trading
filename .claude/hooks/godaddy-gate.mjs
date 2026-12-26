// Runs before every shell command of a Claude session in this repo (.claude/settings.json).
// A GoDaddy bid or purchase always stops for Dvir's click; a direct call to GoDaddy's API is blocked, so the checks in scripts/godaddy.ts cannot be skipped by mistake.
import { readFileSync } from 'node:fs';
const command = String(JSON.parse(readFileSync(0, 'utf8'))?.tool_input?.command ?? '');
const say = (permissionDecision, permissionDecisionReason) => console.log(JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision, permissionDecisionReason } }));
if (/godaddy:spend|godaddy\.ts\S*\s+(\S+\s+)*--spend/.test(command)) say('ask', 'This spends money at GoDaddy: one bid or one purchase. Dvir approves each one himself.');
else if (/\b(curl|wget|fetch|requests|http)\b[\s\S]*api\.godaddy\.com/.test(command)) say('deny', 'Use npm run godaddy (reads) or npm run godaddy:spend (asks Dvir).');
