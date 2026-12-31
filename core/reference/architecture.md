# Architecture

Boundaries keep a change local. For an agent they pay off twice: the same boundaries that limit what a change can break also limit what the agent must read.

## Module first, layers inside

One folder per module, and the layers go in it. The tree inside a module is the same in every stack. Leave out a folder until it has a file, but never rename it.

```
src/
  payments/                              # one module, one responsibility
    domain/                              # the rules; imports nothing
      payment.<ext>
    use-cases/                           # what the module does
      process-payment.<ext>
    interfaces/
      inbound/                           # what the module offers
        process-payment-interface.<ext>
      outbound/                          # what the module needs
        payment-gateway.<ext>
        payment-gateway.contract.<ext>
    adapters/
      inbound/                           # translates the request in
        http-process-payment.<ext>
      outbound/                          # translates the call out
        stripe-payment-gateway.<ext>
        fake-payment-gateway.<ext>
        payments-table.<ext>             # a table this module owns: only its definition
    features/
      process-payment.feature
      steps/process-payment.steps.<ext>
      support/                           # composition root for tests: fast or full wiring
    index.<ext>                          # what other modules may import
  orders/                                # the same shape
  main.<ext>                             # composition root
tests/e2e/                               # one end-to-end test per critical journey
```

Tests live next to what they prove. A stack decides only where modules live, where the entry points are and how files are named.

## Where each piece of code goes

1. **Would it exist if the business ran on paper and phone calls?** If not, it belongs in an adapter: HTTP status codes, SQL, retries.
2. **Must it always hold, whichever operation runs?** If yes, it belongs in the domain: "a shipped order can't be cancelled". If not, it is a step of a use case: save, then refund, then notify.

- **The use case puts the steps in order; the domain decides.** A rule hidden among the steps gets copied into the next use case that needs it.
- **Adapters translate; they do not decide.** Failures need translating too: an adapter turns the provider's errors into the module's results.

## What each folder may import

| Folder | May import |
|---|---|
| `domain/` | Nothing |
| `interfaces/` | `interfaces/`, `domain/` |
| `use-cases/` | `interfaces/`, `domain/` |
| `adapters/` | `interfaces/`, `domain/`, packages, and another module's index file. Outbound adapters also import their module's table files |
| `features/steps/` | The module's inbound interfaces, through the test's composition root |
| Composition roots | Everything, to connect it |

- Only adapters touch the outside: a framework, a database, an external API or another module.
- **The domain, the interfaces and the use cases use only the language itself and what they import.** Many languages can reach the network, the clock or the environment without an import, and then no fake can stand in. What they need from outside comes through an outbound interface.
- An adapter never imports a use case; it calls the inbound interface.
- Modules never form a cycle. To break one: invert one side, announce an event, extract the shared part, or merge the two modules.
- Production code never imports a fake. End-to-end tests never import source code.
- Code in `shared/` imports no module, and the domain, interfaces and use cases never import it. A module that needs the clock declares its own outbound interface for it.

## Inbound and outbound

| | Inbound interface | Outbound interface |
|---|---|---|
| Says | What the module offers | What the module needs |
| Implemented by | The use case | Outbound adapters |
| Called by | Inbound adapters and step definitions | The use case |

The module owns both and writes them in its own words. An interface states behavior, not only types: money units, what happens on a repeat, and every way the call can end.

- **Every use case and every dependency outside the module gets an interface**, even with a single implementation. Internal helpers don't.
- **Narrow interfaces always; universal wrappers never.** Declare only what the module uses, never a whole external API under a neutral name.

## Connecting modules

One module offers, another needs, and an adapter joins them. Only that adapter knows the other module exists. To call another module, a module uses an outbound adapter; to react to an event that another module announces, an inbound one.

- **The index file exports only what the module offers**: inbound interfaces, plain data, the events it announces, and the tables that others may read. Never an adapter, a use case or a domain object.
- **Only ids and plain data cross a boundary.** Each side keeps its own model.
- **Only the composition root knows every part.** It builds the adapters and connects them. There is one for each process.
- **An entry point holds no logic.** One line hands the request to an inbound adapter. Code left there belongs to no module, so no module's tests cover it.

## Data

- **Only the owner writes a table.** Each table has one module that writes it and enforces its rules. To change its data, ask the owner. One database is fine.
- **To read, ask the owner too, by default.** When one query across both modules is clearly simpler, an outbound adapter may read a table that the owner exports. It never writes it, it follows the owner's rules about what may be shown, and its contract suite runs on the real database. When two modules do this all the time, they are probably one module.
- **When two requests can arrive at the same moment, the database keeps the rule:** with a unique index, or with an `UPDATE` whose `WHERE` checks the row it changes. Looking first and writing afterwards is a race, and so is an `INSERT` that looks for a missing row by itself.
- **A table definition has its own file**, `adapters/outbound/<name>-table`: no queries and no logic, so it needs no test. The index file exports it only when another module reads it. Where SQL is written as text, the file holds the table's name, and every query takes the name from there.
- **A copy is fine when it is a fact of its own:** the price paid, not today's price.
- **Data of two modules that must be saved together shares one transaction.** The composition root opens it and passes it to the adapters of both, so no use case knows about it, and each module still writes only its own tables. Refuse before the first save, because returning a failure doesn't roll anything back. Never call an outside service inside it.
- **When half of the work is only useless, save in steps and mark it done last.** Ask what happens if only half is saved: if it does harm, share one transaction, as above. If not, each module saves its part, and the last step marks the work as done. Readers use only what is done; that condition lives in one place, and a scenario covers work that stopped halfway. A second try replaces what the first one left.

*Checked by:* the architecture gate for the imports, the conventions gate for the contract suite, and review for what each query does.

## Events

- **Must both changes be saved together?** Call, in one transaction. **Does this module need the answer to go on?** Call, and wait. Otherwise it may announce an event.
- Name it as a fact, in the words of the module that announces it: `OrderPlaced`, never `ArrangeShipment`.
- Save it in the same transaction as the change it announces, and deliver it afterwards, with what the project already uses for background work. Inside one deployable you need no message broker, and no queue written by hand when a library does it.
- Whoever listens handles a repeated event once. A new version can still read the events that an old one saved.

*Checked by:* the use case tests, on a real database, and review for the name.

## The outside

What you call, or what calls you, and don't control. Expect every call to it to fail, and every call from it to repeat.

- **Every call has a time limit**, and a result of its own for no answer. No answer is not a no: the work may have been done.
- **Every operation can be repeated without harm.** The caller sends a key that identifies it (the order id), and the receiver does the work once per key.
- **Ask again only a few times**, waiting longer each time and with the same key. Then return the uncertain result.
- **Save what you are about to do before you change anything outside.** What the outside has done can't be rolled back, only undone with another call, such as a refund. The spec says what to undo, and when.

*Checked by:* the contract suites when you call, with one test for no answer and one that asks twice; the use case tests when you are called; and the human, who approves the spec.

## Names

| Element | Rule | Inbound | Outbound |
|---|---|---|---|
| The name | The operation, verb first; or the need, in the module's words | `process-payment` | `payment-gateway` |
| Interface | Name + `Interface`; or the name itself | `ProcessPaymentInterface` | `PaymentGateway` |
| Adapter | Channel + name; or technology + name | `http-process-payment` | `stripe-payment-gateway` |
| Fake | `fake` + name | | `fake-payment-gateway` |
| Table | Name + `table` | | `payments-table` |

One operation, one use case: `cancel-order`, never `order-service`. Stack profiles may change the casing, never the words.

## Style

Prefer composition over inheritance, and build every part the same way. Only errors extend a class, and a class that a framework requires you to extend, such as the test world.

## More than one deployable

These rules are for building one deployable. A web app and its worker, built from the same code and shipped together, are one.

Extract a module only for a concrete reason: its load, its team, its technology or its risk is different. Separate the data first, while both sides still run together: replace each query across both modules with a question to the owner or a copy, and each shared transaction with steps that can be undone. Then only adapters change.
