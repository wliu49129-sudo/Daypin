const assert = require('node:assert/strict')
const db = require('./store')()
const service = require('../cloudfunctions/daypin/service')
const phone = (q) => service.phone(db, 'test-a', q)
const token = 'a'.repeat(64)
const desktop = (q) => service.desktop(db, { token, ...q })
const local = {}
global.wx = {
  getStorageSync: (k) => local[k],
  setStorageSync: (k, v) => (local[k] = v),
  setNavigationBarColor() {},
  showModal: async () => ({ confirm: true }),
  showToast() {},
  cloud: { callFunction: async ({ data }) => ({ result: await phone(data) }) },
}
const event = (id, key) => ({ currentTarget: { dataset: { id, key } } })
let p
global.Page = (page) => {
  p = page
  p.setData = function (fields) {
    for (const [key, value] of Object.entries(fields)) {
      if (key.startsWith('edit.')) this.data.edit[key.slice(5)] = value
      else this.data[key] = value
    }
  }
}
const source = '../miniprogram/pages/home/home'
async function run() {
  require('../miniprogram/config').env = ''
  require(source)
  p.onLoad()
  await p.refresh()
  p.data.draft = '预览'
  await p.add()
  assert.equal(p.data.pending.length, 1)
  assert.equal((await phone({ op: 'read' })).items.length, 0)
  delete require.cache[require.resolve(source)]
  require('../miniprogram/config').env = 'mock'
  require(source)
  p.onLoad()
  await p.refresh()
  const { code } = await phone({ op: 'ticket' })
  assert.ok((await desktop({ op: 'pair', code })).board)
  assert.equal((await desktop({ op: 'pair', code })).error, 'unauthorized')
  assert.equal(
    (await desktop({ op: 'read', token: 'b'.repeat(64) })).error,
    'unauthorized',
  )
  p.data.draft = '手动输入'
  await p.add()
  const t = p.items[0]
  const initial = await desktop({ op: 'read' })
  assert.equal(initial.items[0].text, '手动输入')
  assert.equal(
    (await service.phone(db, 'test-b', { op: 'read' })).items.length,
    0,
  )
  await p.toggle(event(t.id, 'star'))
  assert.equal(
    (await desktop({ op: 'write', rev: initial.rev, items: [] })).error,
    'conflict',
  )
  p.edit(event(t.id))
  p.data.edit.text = '修改内容'
  p.data.edit.enabled = true
  await p.save()
  assert.ok(p.items[0].due)
  await p.toggle(event(t.id, 'done'))
  p.review()
  assert.equal(p.data.history.length, 1)
  assert.equal(p.data.history[0].text, '修改内容')
  assert.ok(p.data.cells.some((d) => d.count === 1))
  assert.equal((await desktop({ op: 'read' })).items[0].done, true)
  p.review()
  await p.toggle(event(t.id, 'done'))
  p.edit(event(t.id))
  await p.remove()
  assert.equal((await desktop({ op: 'read' })).items.length, 0)
  const other = { ...t, text: '来自电脑' }
  await desktop({ op: 'write', rev: p.rev, items: [other] })
  await p.refresh()
  assert.equal(p.data.pending[0].text, '来自电脑')
  assert.equal(
    (await desktop({ op: 'write', rev: p.rev, items: [t, t] })).error,
    'invalid',
  )
  await phone({ op: 'revoke' })
  assert.equal((await desktop({ op: 'read' })).error, 'unauthorized')
  const expired = await phone({ op: 'ticket' })
  const realNow = Date.now
  Date.now = () => expired.expires + 1
  assert.equal(
    (await desktop({ op: 'pair', code: expired.code })).error,
    'unauthorized',
  )
  Date.now = realNow
  console.log(
    'OK  preview isolation, manual entry, editing, reminder, calendar, deletion, sync, conflict, account isolation, code replay, expiry, revocation',
  )
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
