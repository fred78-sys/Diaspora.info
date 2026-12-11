"use client";
import { useState } from "react";
const API=process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000/api/v1";
export default function NewsletterAction({token,mode}:{token:string;mode:"confirm"|"unsubscribe"}){
 const [message,setMessage]=useState("");const [busy,setBusy]=useState(false);const [done,setDone]=useState(false);
 async function submit(){setBusy(true);setMessage("");try{const response=await fetch(mode==="confirm"?`${API}/newsletter/confirm?token=${encodeURIComponent(token)}`:`${API}/newsletter/unsubscribe`,mode==="confirm"?{method:"GET"}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token})});const data=await response.json();if(!response.ok)throw new Error(data.detail||"Unable to complete this request.");setMessage(data.message);setDone(true);}catch(e){setMessage(e instanceof Error?e.message:"Unable to complete this request.");}finally{setBusy(false);}}
 return <div className="mt-7 bg-white p-7"><button onClick={submit} disabled={busy||done||!token} className="bg-red-700 px-5 py-3 text-sm font-bold text-white disabled:opacity-50">{busy?"Please wait…":done?"Completed":mode==="confirm"?"Confirm subscription":"Unsubscribe"}</button>{message&&<p role="status" className="mt-4 text-sm">{message}</p>}</div>
}
