'use strict'
const crypto = require('crypto')
const digest = (s) => crypto.createHash('sha256').update(s).digest('hex')
const fail = (error) => ({ error })
const random = (n) => crypto.randomBytes(n).toString('hex')
const MAX = 420000
function dateOK(value, seconds) {
  if (value === null) return true
  if (typeof value !== 'string' || value.length !== (seconds ? 19 : 16))
    return false
  const iso = value.replace(' ', 'T') + (seconds ? '' : ':00') + '.000Z'
  const dt = new Date(iso)
  return (
    value[4] === '-' &&
    value[10] === ' ' &&
    dt.getUTCFullYear() >= 1 &&
    dt.toISOString() === iso
  )
}
function valid(items) {
  if (!Array.isArray(items) || Buffer.byteLength(JSON.stringify(items)) > MAX)
    return false
  const ids = new Set()
  return items.every((t) => {
    if (
      !t ||
      typeof t.id !== 'string' ||
      !/^[a-f0-9]{32}$/.test(t.id) ||
      ids.has(t.id)
    )
      return false
    ids.add(t.id)
    return (
      Object.keys(t).length === 7 &&
      typeof t.text === 'string' &&
      t.text.trim() &&
      Array.from(t.text).length <= 500 &&
      !/[\uD800-\uDFFF]/u.test(t.text) &&
      ['star', 'done', 'archived'].every((k) => typeof t[k] === 'boolean') &&
      (t.done || (!t.archived && !t.completed_at)) &&
      dateOK(t.due, false) &&
      dateOK(t.completed_at, true)
    )
  })
}
function snapshot(b, rev) {
  const result = { rev: b.rev, board: b._id, linked: !!b.device }
  if (rev !== b.rev) result.items = b.items
  return result
}
async function sync(store, b, q, guard) {
  if (q.op === 'read') return snapshot(b, q.rev)
  if (q.op !== 'write' || !valid(q.items)) return fail('invalid')
  if (q.rev !== b.rev) return fail('conflict')
  const ok = await store.update(
    { _id: b._id, rev: b.rev, ...guard },
    { rev: b.rev + 1, items: q.items },
  )
  return ok
    ? { rev: b.rev + 1, board: b._id, linked: !!b.device }
    : fail('conflict')
}
async function phone(store, owner, q) {
  const _id = digest(owner).slice(0, 32)
  let b = await store.find({ _id })
  if (!b) {
    b = { _id, rev: 0, items: [], device: '', ticket: '', expires: 0 }
    try {
      await store.create(b)
    } catch (e) {
      b = await store.find({ _id })
      if (!b) throw e
    }
  }
  if (q.op === 'ticket') {
    const code = random(10)
    const expires = Date.now() + 300000
    await store.update({ _id }, { ticket: digest(code), expires })
    return { code, expires }
  }
  if (q.op === 'revoke') {
    await store.update({ _id }, { ticket: '', expires: 0, device: '' })
    return { linked: false }
  }
  return sync(store, b, q, {})
}
async function desktop(store, q) {
  if (!q || typeof q.token !== 'string' || !/^[0-9a-f]{64}$/.test(q.token))
    return fail('unauthorized')
  const device = digest(q.token)
  if (q.op === 'pair') {
    if (typeof q.code !== 'string' || !/^[0-9a-f]{20}$/.test(q.code))
      return fail('unauthorized')
    const ticket = digest(q.code)
    const b = await store.find({ ticket })
    if (!b || b.expires <= Date.now()) return fail('unauthorized')
    const ok = await store.update(
      { _id: b._id, ticket },
      { device, ticket: '', expires: 0 },
    )
    return ok ? { board: b._id } : fail('unauthorized')
  }
  const b = await store.find({ device })
  if (!b) return fail('unauthorized')
  if (q.op === 'revoke') {
    await store.update({ _id: b._id, device }, { device: '' })
    return { linked: false }
  }
  return sync(store, b, q, { device })
}
module.exports = { desktop, phone, valid }
