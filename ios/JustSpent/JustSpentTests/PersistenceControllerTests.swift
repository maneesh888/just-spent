//
//  PersistenceControllerTests.swift
//  JustSpentTests
//
//  Several controllers can be alive at once (in UI-test mode UserPreferences builds its own next to
//  the app's). If each one loads its own NSManagedObjectModel, `Expense.entity()` becomes ambiguous
//  and the app terminates with "A fetch request must have an entity".
//

import XCTest
import CoreData
@testable import JustSpent

final class PersistenceControllerTests: XCTestCase {

    func testSeparateControllersShareOneManagedObjectModel() {
        let first = PersistenceController(inMemory: true)
        let second = PersistenceController(inMemory: true)

        XCTAssertTrue(first.container.managedObjectModel === second.container.managedObjectModel)
    }

    func testLoadAsyncSharesTheSameManagedObjectModel() {
        let synchronous = PersistenceController(inMemory: true)
        let loaded = expectation(description: "stores loaded")
        var asynchronous: PersistenceController?

        PersistenceController.loadAsync(inMemory: true) { controller in
            asynchronous = controller
            loaded.fulfill()
        }
        wait(for: [loaded], timeout: 5)

        XCTAssertTrue(asynchronous?.container.managedObjectModel === synchronous.container.managedObjectModel)
    }

    func testExpenseResolvesWhileSeveralControllersExist() throws {
        let first = PersistenceController(inMemory: true)
        let second = PersistenceController(inMemory: true)

        XCTAssertTrue(Expense.entity() === first.container.managedObjectModel.entitiesByName["Expense"])
        XCTAssertTrue(Expense.entity() === second.container.managedObjectModel.entitiesByName["Expense"])

        let context = second.container.viewContext
        let expense = Expense(context: context)

        let request = NSFetchRequest<Expense>()
        request.entity = Expense.entity()
        XCTAssertEqual(try context.fetch(request), [expense])
    }
}
