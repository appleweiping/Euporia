#!/usr/bin/env node

import crypto from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const SKILL_ROOT = resolve(__dirname, '..');

const ALLOWED_PLATFORMS = new Set(['wechat', 'whatsapp', 'qq', 'email', 'feishu']);
const ALLOWED_STATUSES = new Set(['drafted', 'prefilled', 'approved', 'sent', 'canceled']);
const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/;

function runtimeRoot() {
  return process.env.COMMUNICATION_ASSISTANT_HOME
    ? resolve(process.env.COMMUNICATION_ASSISTANT_HOME)
    : join(SKILL_ROOT, '.local', 'communication-assistant');
}

function runtimeDirs() {
  const root = runtimeRoot();
  return {
    root,
    config: join(root, 'config'),
    sessions: join(root, 'sessions'),
    outbox: join(root, 'outbox'),
    logs: join(root, 'logs')
  };
}

function ensureDirs() {
  const dirs = runtimeDirs();
  Object.values(dirs).forEach(dir => mkdirSync(dir, { recursive: true, mode: 0o700 }));
  return dirs;
}

function computeSeal({ platform, target, targetId, message }) {
  return crypto
    .createHash('sha256')
    .update(`${platform}\0${target}\0${targetId}\0${message}`, 'utf8')
    .digest('hex');
}

function validateId(id) {
  const value = String(id || '').trim();
  if (!SAFE_ID_RE.test(value)) {
    throw new Error(`Invalid outbox --id "${value}". Only alphanumeric, hyphen, and underscore characters are allowed.`);
  }
  return value;
}

function outboxPath(id) {
  const safeId = validateId(id);
  return join(ensureDirs().outbox, `${safeId}.json`);
}

function readItem(id) {
  const path = outboxPath(id);
  if (!existsSync(path)) throw new Error(`Outbox item not found: ${id}`);
  const item = JSON.parse(readFileSync(path, 'utf8'));
  const expectedSeal = computeSeal(item);
  if (item.receiptSha256 && item.receiptSha256 !== expectedSeal) {
    throw new Error(`Tamper check failed for outbox item ${id}: message or recipient modified after creation.`);
  }
  return item;
}

function writeItem(item) {
  const path = outboxPath(item.id);
  const tmp = `${path}.tmp`;
  writeFileSync(tmp, `${JSON.stringify(item, null, 2)}\n`, { mode: 0o600 });
  renameSync(tmp, path);
}

function usage(exitCode = 0) {
  const text = `Communication Assistant Outbox (Zero-Dependency Node 18+)

Usage:
  node scripts/outbox.js paths
  node scripts/outbox.js create --platform wechat --target "Alice" --message "..." [--context "..."] [--target-id "..."]
  node scripts/outbox.js list [--platform wechat] [--status drafted] [--json]
  node scripts/outbox.js show --id <id>
  node scripts/outbox.js approve --id <id> [--note "human review note"]
  node scripts/outbox.js mark --id <id> --status drafted|prefilled|approved|sent|canceled
  node scripts/outbox.js cancel --id <id>

Platforms:
  wechat, whatsapp, qq, email, feishu
`;
  (exitCode === 0 ? console.log : console.error)(text);
  process.exit(exitCode);
}

function listItems(values) {
  const dirs = ensureDirs();
  const files = readdirSync(dirs.outbox).filter(name => name.endsWith('.json'));
  const items = files
    .map(name => JSON.parse(readFileSync(join(dirs.outbox, name), 'utf8')))
    .filter(item => !values.platform || item.platform === values.platform)
    .filter(item => !values.status || item.status === values.status)
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt));

  if (values.json) {
    console.log(JSON.stringify(items, null, 2));
    return;
  }

  if (items.length === 0) {
    console.log('No outbox items found.');
    return;
  }

  items.forEach(item => {
    const preview = item.message.length > 100 ? `${item.message.slice(0, 100)}...` : item.message;
    console.log(`${item.id} [${item.platform}/${item.status}] ${item.target || '(no target)'}`);
    console.log(`  ${preview}`);
    if (item.context) console.log(`  context: ${item.context}`);
  });
}

function createItem(values) {
  const platform = String(values.platform || '').toLowerCase();
  const message = String(values.message || '');

  if (!ALLOWED_PLATFORMS.has(platform)) {
    throw new Error(`Invalid --platform. Use one of: ${Array.from(ALLOWED_PLATFORMS).join(', ')}`);
  }
  if (!message.trim()) {
    throw new Error('Missing required --message');
  }

  const now = new Date();
  const stamp = now.toISOString().replace(/[-:TZ.]/g, '').slice(0, 14);
  const random = crypto.randomBytes(4).toString('hex');
  const target = values.target || '';
  const targetId = values['target-id'] || '';
  const item = {
    id: `${stamp}-${platform}-${random}`,
    platform,
    target,
    targetId,
    message,
    context: values.context || '',
    status: 'drafted',
    receiptSha256: computeSeal({ platform, target, targetId, message }),
    approvalNote: '',
    createdAt: now.toISOString(),
    updatedAt: now.toISOString()
  };

  writeItem(item);
  console.log(JSON.stringify(item, null, 2));
}

function approveItem(values) {
  const item = readItem(values.id);
  item.status = 'approved';
  item.approvalNote = values.note || 'Approved by user in active session';
  item.approvedAt = new Date().toISOString();
  item.updatedAt = item.approvedAt;
  writeItem(item);
  console.log(JSON.stringify(item, null, 2));
}

function markItem(values) {
  const status = values.status;
  if (!ALLOWED_STATUSES.has(status)) {
    throw new Error(`Invalid --status. Use one of: ${Array.from(ALLOWED_STATUSES).join(', ')}`);
  }
  const item = readItem(values.id);
  if (status === 'sent' && item.status !== 'approved') {
    throw new Error(`Cannot mark item ${item.id} as sent before explicit approval (run "approve --id ${item.id}" first).`);
  }
  item.status = status;
  item.updatedAt = new Date().toISOString();
  writeItem(item);
  console.log(JSON.stringify(item, null, 2));
}

function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      help: { type: 'boolean', short: 'h', default: false },
      json: { type: 'boolean', default: false },
      platform: { type: 'string' },
      target: { type: 'string' },
      'target-id': { type: 'string' },
      message: { type: 'string' },
      context: { type: 'string' },
      id: { type: 'string' },
      status: { type: 'string' },
      note: { type: 'string' }
    }
  });

  const command = positionals[0];
  if (!command || values.help || command === 'help') {
    usage(0);
  }

  switch (command) {
    case 'paths':
      console.log(JSON.stringify(ensureDirs(), null, 2));
      break;
    case 'create':
      createItem(values);
      break;
    case 'list':
      listItems(values);
      break;
    case 'show':
      console.log(JSON.stringify(readItem(values.id), null, 2));
      break;
    case 'approve':
      approveItem(values);
      break;
    case 'mark':
      markItem(values);
      break;
    case 'cancel':
      markItem({ ...values, status: 'canceled' });
      break;
    default:
      console.error(`Unknown command: ${command}`);
      usage(2);
  }
}

try {
  main();
} catch (error) {
  console.error(`Error: ${error.message}`);
  process.exit(1);
}
