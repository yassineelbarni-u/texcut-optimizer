export type Order={reference:string;width:number;quantity:number};
export type Input={fabric:string;width:number;unit:'cm'|'mm';fixed_length?:number;orders:Order[];time_limit:number};
export type Piece={order_index:number;reference:string;width:number;quantity:number};
export type Plan={pieces:Piece[];repetitions:number;used:number;waste:number};
export type Result={status:string;rolls:number;pieces:number;available:number;used:number;waste:number;utilization:number;waste_rate:number;elapsed_ms:number;plans:Plan[]};
export type RecordItem={id:number;created_at:string;input:Input;result:Result};
export type Dashboard={optimizations:number;orders:number;average_utilization:number;average_waste:number;recent:RecordItem[]};
