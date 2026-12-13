package com.justspent.expense.data.database

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import androidx.room.testing.MigrationTestHelper
import androidx.test.core.app.ApplicationProvider
import androidx.test.platform.app.InstrumentationRegistry
import com.justspent.expense.di.DatabaseModule
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import java.math.BigDecimal

/** Saved expenses must survive an app update. */
@RunWith(RobolectricTestRunner::class)
class DatabaseUpgradeTest {

    @get:Rule
    val migrations = MigrationTestHelper(
        InstrumentationRegistry.getInstrumentation(),
        JustSpentDatabase::class.java
    )

    private val context: Context = ApplicationProvider.getApplicationContext()

    @Before
    fun setUp() {
        context.deleteDatabase(DATABASE_NAME)
    }

    @After
    fun tearDown() {
        context.deleteDatabase(DATABASE_NAME)
    }

    @Test
    fun `expense saved by the released version 1 schema is readable by the current app`() = runTest {
        // Version 1 is what every release so far has written. When the version goes up,
        // this fails until a migration from 1 exists.
        migrations.createDatabase(DATABASE_NAME, 1).use { it.execSQL(INSERT_EXPENSE) }

        val database = DatabaseModule.provideJustSpentDatabase(context)
        val expense = database.expenseDao().getExpenseById(EXPENSE_ID)
        database.close()

        assertEquals(BigDecimal("12.50"), expense?.amount)
        assertEquals("AED", expense?.currency)
    }

    @Test
    fun `expenses are kept when no migration reaches the app version`() {
        val database = DatabaseModule.provideJustSpentDatabase(context)
        database.openHelper.writableDatabase.apply {
            execSQL(INSERT_EXPENSE)
            version = UNKNOWN_VERSION
        }
        database.close()

        val reopened = DatabaseModule.provideJustSpentDatabase(context)
        val openFailure = runCatching { reopened.openHelper.writableDatabase }.exceptionOrNull()
        reopened.close()

        assertEquals("stored expenses", 1, storedExpenseCount())
        assertTrue("opening must fail, was $openFailure", openFailure is IllegalStateException)
    }

    private fun storedExpenseCount(): Int =
        SQLiteDatabase.openDatabase(
            context.getDatabasePath(DATABASE_NAME).path,
            null,
            SQLiteDatabase.OPEN_READWRITE
        ).use { database ->
            database.rawQuery("SELECT COUNT(*) FROM expenses", null).use { cursor ->
                cursor.moveToFirst()
                cursor.getInt(0)
            }
        }

    private companion object {
        const val DATABASE_NAME = "just_spent_database"
        const val EXPENSE_ID = "kept-expense"
        const val UNKNOWN_VERSION = 99
        const val INSERT_EXPENSE =
            "INSERT INTO expenses (id, user_id, amount, currency, category, transaction_date, " +
                "created_at, updated_at, source, status, is_recurring) VALUES " +
                "('$EXPENSE_ID', 'default_user', '12.50', 'AED', 'Grocery', '2026-01-15T10:30', " +
                "'2026-01-15T10:30', '2026-01-15T10:30', 'manual', 'active', 0)"
    }
}
