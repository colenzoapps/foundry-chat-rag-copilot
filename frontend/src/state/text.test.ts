import { describe, expect, it } from 'vitest'
import { cleanAnswer } from './text'

describe('cleanAnswer', () => {
  it('removes complete file citation markers', () => {
    expect(cleanAnswer('Cosmos DB vector search. fileciteturn0file0turn0file1 Next'))
      .toBe('Cosmos DB vector search.  Next')
  })

  it('hides a marker that is still streaming in', () => {
    expect(cleanAnswer('Answer so far filecitetur')).toBe('Answer so far ')
  })

  it('leaves normal text untouched', () => {
    expect(cleanAnswer('Plain **markdown** ([a.com](https://a.com))')).toBe('Plain **markdown** ([a.com](https://a.com))')
  })
})
