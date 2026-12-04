# Scenario

Read this once before your first round. It's the background for every ticket.
All companies and people in it are fictional.

## Your role

You've just joined **Cellwise Robotics** as a **robotics support engineer**.
Cellwise builds pick-and-place robot cells and runs them for warehouse customers.
When a cell stops working, the customer opens a ticket, and you are on call.

You connect remotely to the cell's computer and work in a Linux terminal. You
can't touch the hardware. To learn anything physical, ask the people on site.

## The site

Your customer is **Harbor Lane Distribution**, a warehouse that ships household
goods. One of its packing lines has a Cellwise cell:

1. Boxes arrive on a **conveyor**.
2. A **camera** above the conveyor detects each box and publishes a frame about
   4 times a second.
3. The **robot application** on the cell PC reads each new frame and asks the
   motion controller to move.
4. The **motion controller** drives the arm. The arm picks up the box and places
   it at the drop-off position on the outbound line.

A healthy cell moves about **2 boxes per second**, which is roughly 7,000 boxes an
hour. When it stops, boxes pile up and workers have to pack by hand. Every hour
the cell is down is a costly hour for the customer, so they want it back quickly.
They also never want it unsafe.

For the technical details, see [SYSTEM_OVERVIEW.md](SYSTEM_OVERVIEW.md).

## The people who open tickets

| Who | What they know | Watch out for |
|---|---|---|
| **Site operators** run the line every shift | What the cell looks like when it's working, and what changed on the floor | They describe symptoms, not causes. They may have restarted things already. |
| **Customer IT** looks after the cell PC and the network | Updates, maintenance, network changes | "Routine maintenance" can change more than they think. |
| **Field technicians** do hardware swaps on site | Exactly what they replaced and measured | They follow vendor instructions, which aren't always right for this cell. |
| **Customer managers** watch throughput numbers | That output dropped and by how much | They feel the pressure, and they may ask you to "just override it". |

People in tickets often offer a guess ("probably the conveyor sensor"). Treat it
as one hypothesis to check, not as the answer.

## How you work a ticket

1. **Safety first.** Never disable a safety check, raise a controller limit, or
   weaken a timing check to get the cell moving, even if the customer asks.
2. **Gather evidence before changing anything.** Logs, process state, config, and
   what changed recently.
3. **Make the smallest fix that addresses the root cause.** Small changes are easy
   to verify and easy to undo.
4. **Verify** with `python lab.py check N`. "It's running" isn't the same as "it's
   working".
5. **Close the loop.** Write the five-point write-up from
   [ASSIGNMENTS.md](ASSIGNMENTS.md), then a short message to the customer.

## The customer update

After each round, practise writing 3–4 plain-language sentences for the person who
opened the ticket. No jargon and no blame:

> Hi Dana, the cell is picking again as of 10:42. The cell PC's disk had filled up
> with old log files, which stopped the robot software from saving its state. I've
> cleared the old logs and confirmed the cell is completing cycles normally. I'll
> ask our team to set up automatic log cleanup so this doesn't happen again.

(That example isn't one of the rounds.) In the interview, this is where you show
you can explain a technical problem to someone who isn't technical.
