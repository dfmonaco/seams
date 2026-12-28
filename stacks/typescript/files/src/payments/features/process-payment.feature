@payments
Feature: Process payment
  As a customer
  I want to pay for my order
  So that it can be shipped

  Rule: Amounts must be positive

    @PAY-1
    Scenario: Accept a positive amount
      Given a pending order
      When the customer pays 1000
      Then the payment is accepted
      And the order was charged once

    @PAY-1
    Scenario: Reject a zero amount
      Given a pending order
      When the customer pays 0
      Then the payment is rejected because the amount is invalid
      And the order was not charged

  Rule: An order is charged at most once

    @PAY-2
    Scenario: Paying twice for the same order charges once
      Given a pending order
      And the customer paid 1000
      When the customer pays 1000
      Then the payment is accepted
      And the order was charged once

  Rule: A failed charge is reported with its reason

    @PAY-3
    Scenario: The card is declined
      Given a pending order
      And the customer's card will be declined
      When the customer pays 1000
      Then the payment is rejected because the card was declined
      And the order was not charged

    @PAY-3
    Scenario: The payment provider is unavailable
      Given a pending order
      And the payment provider is unavailable
      When the customer pays 1000
      Then the payment is rejected because the provider is unavailable
      And the order was not charged

    @PAY-3
    Scenario: The provider's answer gets lost
      Given a pending order
      And the payment provider's answer will get lost
      When the customer pays 1000
      Then it is unknown whether the payment went through
