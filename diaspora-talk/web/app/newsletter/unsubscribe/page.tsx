import SiteHeader from "../../components/SiteHeader";
import NewsletterAction from "../NewsletterAction";
export const metadata={title:"Unsubscribe from newsletter"};
export default async function UnsubscribePage({searchParams}:{searchParams:Promise<{token?:string}>}){const {token=""}=await searchParams;return <><SiteHeader/><main className="container max-w-2xl py-12"><p className="kicker text-red-700">Newsletter</p><h1 className="mt-2 text-3xl font-black">Unsubscribe</h1><p className="mt-3 text-sm leading-6 text-neutral-600">Use the button below to stop Diaspora Talk newsletter emails for this address.</p><NewsletterAction token={token} mode="unsubscribe"/></main></>}
