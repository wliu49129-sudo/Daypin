// Used only by the local tests, never included in a deployed cloud function.
module.exports = function memory() {
  const rows = []
  const find = (q) =>
    rows.find((r) => Object.keys(q).every((k) => r[k] === q[k]))
  return {
    async find(q) {
      const r = find(q)
      return r && JSON.parse(JSON.stringify(r))
    },
    async create(r) {
      if (find({ _id: r._id })) throw Error('duplicate')
      rows.push({ ...r })
    },
    async update(q, data) {
      const row = find(q)
      if (row) Object.assign(row, data)
      return !!row
    },
  }
}
