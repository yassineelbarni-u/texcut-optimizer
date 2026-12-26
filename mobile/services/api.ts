import {Input,RecordItem,Result,Dashboard} from '../types';
const BASE=(process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8010').replace(/\/$/,'');
async function request<T>(path:string,options?:RequestInit):Promise<T>{
 const response=await fetch(`${BASE}${path}`,{...options,headers:{'Content-Type':'application/json',...options?.headers}});
 if(!response.ok){let message=`Erreur HTTP ${response.status}`;try{const body=await response.json();message=typeof body.detail==='string'?body.detail:JSON.stringify(body.detail)}catch{}throw new Error(message)}
 return response.status===204?undefined as T:response.json();
}
export const api={
 dashboard:()=>request<Dashboard>('/api/dashboard'),
 history:()=>request<RecordItem[]>('/api/optimizations'),
 detail:(id:number)=>request<RecordItem>(`/api/optimizations/${id}`),
 optimize:(input:Input)=>request<RecordItem>('/api/optimizations',{method:'POST',body:JSON.stringify(input)}),
 compare:(input:Input)=>request<{ffd:Result;ortools:Result}>('/api/compare',{method:'POST',body:JSON.stringify(input)}),
 remove:(id:number)=>request<void>(`/api/optimizations/${id}`,{method:'DELETE'}),
 pdfUrl:(id:number)=>`${BASE}/api/optimizations/${id}/pdf`,
 base:BASE,
};
