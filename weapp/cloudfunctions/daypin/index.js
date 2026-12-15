'use strict'
const cloud = require('wx-server-sdk')
const service = require('./service')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()
const records = db.collection('daypin_boards')
const store = {
  async find(query) {
    return (await records.where(query).limit(1).get()).data[0]
  },
  async create(record) {
    await records.add({ data: record })
  },
  async update(query, data) {
    const result = await records.where(query).update({ data })
    return result.stats.updated === 1
  },
}
exports.main = async (event) => {
  const http = !!(event && event.httpMethod)
  let result = { error: 'unauthorized' }
  try {
    if (http) {
      if (
        event.httpMethod === 'POST' &&
        typeof event.body === 'string' &&
        event.body.length <= 800000
      ) {
        const text = event.isBase64Encoded
          ? Buffer.from(event.body, 'base64').toString()
          : event.body
        result = await service.desktop(store, JSON.parse(text))
      }
    } else {
      // Only use authenticated server context, never client-supplied IDs.
      const { OPENID, APPID } = cloud.getWXContext()
      if (OPENID && APPID && APPID === process.env.DAYPIN_APPID) {
        result = await service.phone(store, APPID + '/' + OPENID, event)
      }
    }
  } catch (_) {
    result = { error: 'unavailable' }
  }
  return http
    ? {
        statusCode: 200,
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'no-store',
        },
        body: JSON.stringify(result),
      }
    : result
}
