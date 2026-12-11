import SiteHeader from "../../components/SiteHeader";
import NewsletterAction from "../NewsletterAction";
export const metadata={title:"Confirm newsletter subscription"};
export default async function ConfirmPage({searchParams}:{searchParams:Promise<{token?:string}>}){const {token=""}=await searchParams;return <><SiteHeader/><main className="container max-w-2xl py-12"><p className="kicker text-red-700">Newsletter</p><h1 className="mt-2 text-3xl font-black">Confirm your subscription</h1><p className="mt-3 text-sm leading-6 text-neutral-600">Confirm that you want to receive Diaspora Talk email updates. This link expires after 24 hours.</p><NewsletterAction token={token} mode="confirm"/></main></>}
