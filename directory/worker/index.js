const api = '/last-moon/v1'
const hex = /^[a-f0-9]{64}$/
function reply(data, status=200) {
  return Response.json(data, {status, headers: {'cache-control':'no-store','x-content-type-options':'nosniff'}})
}
function publicIPv4(ip) {
  if (!ip || !/^\d{1,3}(\.\d{1,3}){3}$/.test(ip)) return false
  const parts=ip.split('.').map(Number)
  const [a,b,c]=parts
  return parts.join('.')===ip && parts.every(n=>n<256) && a>0 && a<224 &&
    ![10,127].includes(a) && !(a===100 && b>=64 && b<=127) &&
    !(a===169 && b===254) && !(a===172 && b>=16 && b<=31) &&
    !(a===192 && (b===168 || (b===0 && (c===0 || c===2)) || (b===88 && c===99))) &&
    !(a===198 && (b===18 || b===19 || (b===51 && c===100))) &&
    !(a===203 && b===0 && c===113)
}
async function handle(request,db) {
  const path = new URL(request.url).pathname
  if (path==='/') return reply({service:'Last Moon Online',directory:api,expirySeconds:65})
  if (path!==api) return reply({},404)
  const now=Math.floor(Date.now()/1000)
  if (request.method==='GET') {
    const {results}=await db.prepare('SELECT name, address, port, players, locked, pin FROM rooms WHERE expires > ? ORDER BY name LIMIT 64').bind(now).all()
    return reply(results.map(row=>({...row,locked:!!row.locked})))
  }
  if (request.method!=='POST') return reply({},405)
  // The trusted edge supplies the address. Never accept addresses from a listing.
  const address=request.headers.get('CF-Connecting-IP')
  if (!publicIPv4(address)) return reply({error:'Public IPv4 required'},422)
  const size=Number(request.headers.get('content-length'))
  if (!(size>0 && size<=2048) || request.headers.get('content-type')!=='application/json' || request.headers.has('content-encoding')) return reply({},400)
  const data=await request.json().catch(()=>null)
  if (!data || typeof data!=='object') return reply({},400)
  if (data.probe===true) return reply({address})
  const {name,port,players,locked,pin,token,remove}=data
  if (typeof name!=='string' || !name.trim() || Array.from(name).length>28 ||
      /[\p{C}\p{Zl}\p{Zp}]/u.test(name) || /[^\S ]/u.test(name) ||
      !Number.isInteger(port) || port<1024 || port>65535 ||
      !Number.isInteger(players) || players<0 || players>249 ||
      typeof locked!=='boolean' || typeof remove!=='boolean' ||
      typeof pin!=='string' || !hex.test(pin) || typeof token!=='string' || !hex.test(token)) return reply({},400)
  const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(token))
  const owner=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
  const clean=db.prepare('DELETE FROM rooms WHERE expires <= ?').bind(now)
  if (remove) {
    await db.batch([clean,db.prepare('DELETE FROM rooms WHERE address=? AND port=? AND owner=?').bind(address,port,owner)])
    return reply({ok:true})
  }
  // Serialize expiration, per-address limits and token ownership with the write.
  const save=db.prepare(`INSERT INTO rooms (address,port,name,players,locked,pin,owner,expires)
    SELECT ?,?,?,?,?,?,?,? WHERE EXISTS(SELECT 1 FROM rooms WHERE address=? AND port=?)
      OR ((SELECT COUNT(*) FROM rooms)<64 AND (SELECT COUNT(*) FROM rooms WHERE address=?)<4)
    ON CONFLICT(address,port) DO UPDATE SET name=excluded.name, players=excluded.players,
      locked=excluded.locked, pin=excluded.pin, expires=excluded.expires
    WHERE rooms.owner=excluded.owner`).bind(address,port,name.trim(),players,Number(locked),pin,owner,now+65,address,port,address)
  const [,result]=await db.batch([clean,save])
  return result.meta.changes ? reply({ok:true}) : reply({},409)
}
export default {
  async fetch(request,env) {
    try { return await handle(request,env.DB) }
    catch { return reply({error:'Directory unavailable'},503) }
  }
}
