import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import App from '../App.vue'

describe('App', () => {
  it('se muestra', () => {
    const envoltorio = mount(App)

    expect(envoltorio.text()).toContain('Amorfi')
  })
})
