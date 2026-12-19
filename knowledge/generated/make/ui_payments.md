# payments screen (MAKE (ERP))

User interface file `routes/Payments/payments.js` in the MAKE (ERP) application.
Shown inside: App.

## payments screen (MAKE (ERP)) - buttons and actions

- **Pay ${showPricingAccordingToCurrency(
            (
              ((bi** (handler `onFinish`): opens Modal
- **Pay Now** (handler `fetchPaymentMethod`): calls GET /customer/payment-methods -> backend `getUserpaymentData` (routes/UserRoute.js); calls POST /customer/payment-intent -> backend `createPaymentIntent` (routes/UserRoute.js)
- **Add Card** (handler `setAddNewCard`): changes what is shown on the screen (addNewCard)
- **Pay ${showPricingAccordingToCurrency(
                        ((bill.s** (handler `handlePaymentIntent`): opens Modal; calls POST /customer/payment-method/checkout -> backend `confirmPaymentMethod` (routes/UserRoute.js)
- **Back** (handler `navigate`): goes to page /get-instant-quote/checkout
- **Place Order** (handler `handleSubmit`): goes to page /get-instant-quote/checkout, /get-instant-quote/checkout; calls GET /company; shows: "Failed to place order! Please try again later."; "Something went wrong"

## payments screen (MAKE (ERP)) - fields and columns

- Pay Later = `text2`

## payments screen (MAKE (ERP)) - data loaded

- GET /customer/payment-methods
