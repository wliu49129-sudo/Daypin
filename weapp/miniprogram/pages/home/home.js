const { env } = require('../../config')
const pad = (n) => ('0' + n).slice(-2)
const day = (d) =>
  [
    String(d.getFullYear()).padStart(4, '0'),
    pad(d.getMonth() + 1),
    pad(d.getDate()),
  ].join('-')
const clock = (d) => pad(d.getHours()) + ':' + pad(d.getMinutes())
const uid = () =>
  Array.from({ length: 32 }, () =>
    Math.floor(Math.random() * 16).toString(16),
  ).join('')
const compare = (a, b) => (a === b ? 0 : a < b ? -1 : 1)
const sort = (a, b) =>
  Number(b.star) - Number(a.star) ||
  compare(a.due || '9999-99', b.due || '9999-99')
const previewKey = 'daypin-preview-v1'
const errors = {
  unauthorized: '请检查小程序和云函数的 AppID',
  conflict: '另一端刚刚更新，请核对后重试',
  invalid: '请检查内容、日期或清单容量',
  unavailable: '连接失败，请检查网络与云配置',
}
function notify(title) {
  wx.showToast({ title, icon: 'none', duration: 2600 })
}
Page({
  data: {
    preview: !env,
    night: false,
    open: true,
    review: false,
    linked: false,
    pending: [],
    finished: [],
    draft: '',
    edit: null,
    state: '加载中',
    date: '',
    month: '',
    selected: '',
    weeks: ['一', '二', '三', '四', '五', '六', '日'],
    busy: false,
  },
  onLoad() {
    this.items = []
    this.rev = -1
    this.setData({
      night: !!wx.getStorageSync('daypin-night'),
      month: day(new Date()).slice(0, 7),
    })
    this.theme()
    this.render()
  },
  onShow() {
    this.refresh()
    clearInterval(this.timer)
    if (env) this.timer = setInterval(() => this.refresh(), 15000)
  },
  onHide() {
    clearInterval(this.timer)
  },
  onUnload() {
    clearInterval(this.timer)
  },
  onPullDownRefresh() {
    this.refresh().finally(() => wx.stopPullDownRefresh())
  },
  async call(q) {
    if (!env) {
      const b = wx.getStorageSync(previewKey) || { rev: 0, items: [] }
      if (q.op === 'write') {
        if (q.rev !== b.rev) throw Error('conflict')
        b.rev++
        b.items = q.items
        wx.setStorageSync(previewKey, b)
      }
      return b
    }
    const { result } = await wx.cloud.callFunction({ name: 'daypin', data: q })
    if (
      !result ||
      result.error ||
      (['read', 'write'].includes(q.op) && !Number.isInteger(result.rev))
    )
      throw Error((result && result.error) || 'unavailable')
    return result
  },
  async refresh() {
    if (this.loading || this.data.busy) return
    this.loading = true
    const rev = this.rev
    try {
      const r = await this.call({ op: 'read', rev })
      if (rev !== this.rev || this.data.busy) return
      if (r.items) this.items = r.items
      this.rev = r.rev
      this.setData({ state: env ? '已同步' : '本地预览', linked: !!r.linked })
      this.render()
    } catch (e) {
      this.setData({ state: '同步失败 · 点此重试' })
    } finally {
      this.loading = false
    }
  },
  async write(items, extra = {}) {
    if (this.data.busy) return
    if (this.rev < 0) {
      notify('请先连接云端')
      this.refresh()
      return
    }
    this.setData({ busy: true, state: '保存中' })
    let reload = false
    try {
      const r = await this.call({ op: 'write', items, rev: this.rev })
      this.items = items
      this.rev = r.rev
      this.setData({ ...extra, state: env ? '已同步' : '本地预览' })
      this.render()
    } catch (e) {
      reload = e.message === 'conflict'
      this.setData({ state: '未保存 · 点此刷新' })
      notify(errors[e.message] || '未能确认保存，请刷新核对')
    } finally {
      this.setData({ busy: false })
      if (reload) this.refresh()
    }
  },
  render() {
    const now = new Date(),
      today = day(now)
    const todo = this.items.filter((t) => !t.archived)
    const finished = todo.filter((t) => t.done)
    const pending = todo
      .filter((t) => !t.done)
      .sort(sort)
      .map((t) => ({
        ...t,
        late: t.due && t.due <= today + ' ' + clock(now),
        time: t.due && t.due.replace(today, '今天'),
      }))
    const [y, m] = this.data.month.split('-').map(Number)
    const counts = {},
      history = this.items
        .filter((t) => t.done)
        .map((t) => {
          const date = (t.completed_at || '').slice(0, 10)
          counts[date] = (counts[date] || 0) + 1
          return {
            ...t,
            date,
            when: (t.completed_at || '日期未知').slice(0, 16),
          }
        })
        .filter((t) =>
          this.data.selected === 'unknown'
            ? !t.date
            : this.data.selected
              ? t.date === this.data.selected
              : t.date.slice(0, 7) === this.data.month,
        )
        .sort((a, b) => compare(b.when, a.when))
    const cells = Array.from(
      { length: (new Date(y, m - 1, 1).getDay() + 6) % 7 },
      (_, i) => ({ date: 'empty' + i }),
    )
    for (let n = 1; n <= new Date(y, m, 0).getDate(); n++) {
      const date = this.data.month + '-' + pad(n)
      cells.push({ date, n, count: counts[date] || 0, today: date === today })
    }
    this.setData({
      date:
        now.getMonth() +
        1 +
        '月' +
        now.getDate() +
        '日  周' +
        '日一二三四五六'[now.getDay()],
      pending,
      finished,
      total: todo.length,
      percent: todo.length
        ? Math.round((100 * finished.length) / todo.length)
        : 0,
      cells,
      history,
      unknown: counts[''] || 0,
    })
  },
  type(e) {
    this.setData({ draft: e.detail.value })
  },
  add() {
    const text = this.data.draft.trim()
    if (!text) return
    const t = {
      id: uid(),
      text,
      star: false,
      due: null,
      done: false,
      archived: false,
      completed_at: null,
    }
    return this.write([t, ...this.items], { draft: '' })
  },
  toggle(e) {
    const { id, key } = e.currentTarget.dataset,
      now = new Date()
    if (!['star', 'done'].includes(key)) return
    return this.write(
      this.items.map((t) =>
        t.id !== id
          ? t
          : {
              ...t,
              [key]: !t[key],
              completed_at:
                key === 'star'
                  ? t.completed_at
                  : t.done
                    ? null
                    : day(now) + ' ' + clock(now) + ':' + pad(now.getSeconds()),
            },
      ),
    )
  },
  edit(e) {
    const id = e.currentTarget.dataset.id
    const t = this.items.find((t) => t.id === id)
    if (id && !t) return
    this.original = t
    const date = new Date(Date.now() + 3600000)
    this.setData({
      edit: {
        text: t ? t.text : this.data.draft,
        id: id || '',
        star: t ? t.star : false,
        enabled: !t || !!t.due,
        date: t && t.due ? t.due.slice(0, 10) : day(date),
        time: t && t.due ? t.due.slice(11) : clock(date),
      },
    })
  },
  change(e) {
    this.setData({ ['edit.' + e.currentTarget.dataset.key]: e.detail.value })
  },
  close() {
    if (!this.data.busy) this.setData({ edit: null })
  },
  current() {
    const now = this.items.find((t) => t.id === this.data.edit.id)
    if (!now || Object.keys(now).some((k) => now[k] !== this.original[k])) {
      notify('此项已在另一端更改，请重新打开')
      return false
    }
    return true
  },
  save() {
    const e = this.data.edit,
      text = e.text.trim()
    if (!text) return notify('请填写待办内容')
    const fields = {
      text,
      star: e.star,
      due: e.enabled ? e.date + ' ' + e.time : null,
    }
    if (!e.id)
      return this.write(
        [
          {
            ...fields,
            id: uid(),
            done: false,
            archived: false,
            completed_at: null,
          },
          ...this.items,
        ],
        { edit: null, draft: '' },
      )
    if (this.current())
      return this.write(
        this.items.map((t) => (t.id === e.id ? { ...t, ...fields } : t)),
        { edit: null },
      )
  },
  async remove() {
    const id = this.data.edit.id
    const r = await wx.showModal({
      title: '删除这项待办？',
      content: '两端都会删除，完成记录也会移除。',
      confirmText: '删除',
      confirmColor: '#cb4343',
    })
    if (
      r.confirm &&
      this.data.edit &&
      this.data.edit.id === id &&
      this.current()
    )
      return this.write(
        this.items.filter((t) => t.id !== id),
        { edit: null },
      )
  },
  fold() {
    this.setData({ open: !this.data.open })
  },
  review() {
    this.setData({
      review: !this.data.review,
      selected: '',
      month: day(new Date()).slice(0, 7),
    })
    this.render()
  },
  shift(e) {
    const [y, m] = this.data.month.split('-').map(Number)
    const month = day(
      new Date(y, m - 1 + Number(e.currentTarget.dataset.step), 1),
    ).slice(0, 7)
    if (month < '1000-01' || month > '9999-12') return
    this.setData({ month, selected: '' })
    this.render()
  },
  select(e) {
    let date = e.currentTarget.dataset.date || ''
    if (date.startsWith('empty')) return
    if (date === 'today') {
      date = day(new Date())
      this.setData({ month: date.slice(0, 7) })
    }
    this.setData({ selected: date })
    this.render()
  },
  theme() {
    const dark = this.data.night
    wx.setNavigationBarColor({
      frontColor: dark ? '#ffffff' : '#000000',
      backgroundColor: dark ? '#182945' : '#d9edff',
    })
  },
  dark() {
    this.setData({ night: !this.data.night })
    wx.setStorageSync('daypin-night', this.data.night)
    this.theme()
  },
  async pair() {
    if (!env)
      return wx.showModal({
        title: '本地预览',
        content:
          '此处的清单只保存在预览设备上。请按项目内的开通指南配置微信云开发，再与电脑配对。',
        showCancel: false,
      })
    if (this.data.busy) return
    try {
      const options = ['生成电脑配对码']
      if (this.data.linked) options.push('断开已连接的电脑')
      const { tapIndex } = await wx.showActionSheet({ itemList: options })
      if (tapIndex === 1) {
        const r = await wx.showModal({
          title: '断开电脑？',
          content: '电脑和云端都保留现有清单。新修改不再同步。',
        })
        if (r.confirm) {
          await this.call({ op: 'revoke' })
          this.setData({ linked: false })
          notify('已断开')
        }
        return
      }
      const { code } = await this.call({ op: 'ticket' })
      await wx.showModal({
        title: '配对码 · 5 分钟内有效',
        content:
          code.match(/.{4}/g).join(' ') +
          '\n\n电脑挂件 → ⋯ → 微信小程序同步。配对后会合并两边的清单与历史，替换旧电脑。请勿分享配对码。',
        showCancel: false,
        confirmText: '知道了',
      })
      this.refresh()
    } catch (e) {
      if (!String(e.errMsg).includes('cancel')) notify('请检查网络和云配置')
    }
  },
})
