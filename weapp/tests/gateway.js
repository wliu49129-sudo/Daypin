const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const db = require('./store')()
const collection = {
  where(q) {
    return {
      limit() {
        return this
      },
      async get() {
        return { data: [await db.find(q)].filter(Boolean) }
      },
      async update({ data }) {
        return { stats: { updated: Number(await db.update(q, data)) } }
      },
    }
  },
  async add({ data }) {
    await db.create(data)
  },
}
let ctx = {}
const cloud = {
  init() {},
  database: () => ({ collection: () => collection }),
  getWXContext: () => ctx,
}
const entry = {}
const code = readFileSync(
  require.resolve('../cloudfunctions/daypin/index.js'),
  'utf8',
)
new Function('require', 'exports', 'process', code)(
  (name) =>
    name === 'wx-server-sdk'
      ? cloud
      : require('../cloudfunctions/daypin/service'),
  entry,
  { env: { DAYPIN_APPID: 'mock-app' } },
)
async function http(body) {
  const result = await entry.main({
    httpMethod: 'POST',
    body: JSON.stringify(body),
  })
  assert.equal(result.statusCode, 200)
  return JSON.parse(result.body)
}
async function run() {
  assert.equal(
    (await entry.main({ op: 'ticket', OPENID: 'fake' })).error,
    'unauthorized',
  )
  ctx = { OPENID: 'phone', APPID: 'wrong' }
  assert.equal((await entry.main({ op: 'ticket' })).error, 'unauthorized')
  ctx.APPID = 'mock-app'
  const { code } = await entry.main({ op: 'ticket' })
  const token = '6'.repeat(64)
  assert.equal((await http({ op: 'ticket' })).error, 'unauthorized')
  assert.ok((await http({ op: 'pair', token, code })).board)
  assert.equal((await http({ op: 'read', token })).rev, 0)
  assert.equal((await http({ op: 'write', token, rev: 0, items: [] })).rev, 1)
  assert.equal((await entry.main({ op: 'read' })).rev, 1)
  console.log(
    'OK  mocked CloudBase SDK, AppID check, phone vs HTTP, pair, read, versioned write',
  )
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
