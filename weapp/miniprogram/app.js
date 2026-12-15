const { env } = require('./config')
App({
  onLaunch() {
    if (env) wx.cloud.init({ env, traceUser: false })
  },
})
