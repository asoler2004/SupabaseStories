-- Temporary script to disable RLS for testing purposes
-- WARNING: This removes security restrictions. Use only for testing!

-- Disable RLS on stories table (for testing only)
ALTER TABLE stories DISABLE ROW LEVEL SECURITY;

-- Alternative: Create a permissive policy for anonymous users (more secure)
-- Uncomment the lines below if you prefer this approach instead:

/*
-- Enable RLS but allow anonymous inserts
ALTER TABLE stories ENABLE ROW LEVEL SECURITY;

-- Drop existing restrictive policies
DROP POLICY IF EXISTS "Users can insert their own stories" ON stories;

-- Create permissive policy for inserts (allows any user_id)
CREATE POLICY "Allow anonymous story inserts" ON stories
    FOR INSERT WITH CHECK (true);

-- Keep restrictive policies for other operations
CREATE POLICY "Users can view their own stories" ON stories
    FOR SELECT USING (auth.uid()::text = user_id OR auth.uid() IS NULL);

CREATE POLICY "Users can update their own stories" ON stories
    FOR UPDATE USING (auth.uid()::text = user_id);

CREATE POLICY "Users can delete their own stories" ON stories
    FOR DELETE USING (auth.uid()::text = user_id);
*/

-- Note: Remember to re-enable RLS in production:
-- ALTER TABLE stories ENABLE ROW LEVEL SECURITY;