const service = require('../cloudfunctions/daypin/service')
const db = require('./store')()
const input = require('readline').createInterface({ input: process.stdin })
input.on('line', async (line) => {
  const [source, q] = JSON.parse(line)
  const r =
    source === 'phone'
      ? await service.phone(db, 'test-user', q)
      : await service.desktop(db, q)
  console.log(JSON.stringify(r))
})
