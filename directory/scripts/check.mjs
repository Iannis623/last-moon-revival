import worker from '../worker/index.js'
import {DatabaseSync} from 'node:sqlite'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const sql=new DatabaseSync(':memory:')
sql.exec(readFileSync('drizzle/0000_rooms.sql','utf8'))
const DB={prepare(q) {
  const statement=sql.prepare(q)
  return {bind(...args){return {all:()=>({results:statement.all(...args)}),run:()=>({meta:statement.run(...args)})}}}
}, batch:arr=>arr.map(x=>x.run())}
const ip='93.184.216.34'
async function call(data,addr=ip) {
 const body=JSON.stringify(data)
 const req=new Request('https://example.test/last-moon/v1',body?{method:'POST',headers:{'CF-Connecting-IP':addr,'content-type':'application/json','content-length':String(body.length)},body}:undefined)
 return worker.fetch(req,{DB})
}
const row={name:'Moonrise',pin:'a'.repeat(64),token:'c'.repeat(64),players:0,port:40120,locked:false,remove:false,address:'127.0.0.1'}
const list=async()=>await (await call()).json()
assert.deepEqual(await list(),[])
assert.equal((await call(row,'127.0.0.1')).status,422)
assert.equal((await call({...row,players:-1})).status,400)
assert.equal((await call(row)).status,200)
assert.equal((await call({...row,token:'e'.repeat(64)})).status,409)
assert.equal((await call({...row,players:2})).status,200)
const {token,remove,...expected}=row
assert.deepEqual(await list(),[{...expected,players:2,address:ip}])
await call({...row,remove:true,token:'e'.repeat(64)})
assert.equal((await list()).length,1)
await call({...row,remove:true})
assert.deepEqual(await list(),[])
for(let i=0;i<5;i++) assert.equal((await call({...row,port:40120+i})).status,i<4?200:409)
const base=Date.now()
Date.now=()=>base+66000
assert.deepEqual(await list(),[])
console.log('PASS directory lease, privacy, ownership, expiry, capacity and removal')
