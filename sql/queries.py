SQL_BATCH_INSERT="""
                    INSERT INTO raw_pokemon(
                        load_id
                        , pokemon_id
                        , http_status
                        , payload
                        )
                    VALUES %s
                    ON CONFLICT (load_id, pokemon_id) DO NOTHING
                """

SQL_RUNNING_PROCESS_FIND="""
                            SELECT
                                load_id
                                , run_date
                            FROM load_log
                            WHERE status = 'running';
                        """

SQL_LOADED_IDS_FIND="""
                        SELECT
                            pokemon_id
                        FROM raw_pokemon
                        WHERE load_id = %s
                    """

SQL_ABANDON_LOAD="""
                    UPDATE load_log
                    SET 
                        status = 'abandoned'
                        , finished_at = NOW()
                    WHERE load_id = %s
                """

SQL_INSERT_NEW_LOAD_PROCESS="""
                                INSERT INTO load_log(
                                    run_date
                                    )
                                VALUES
                                    (current_date)
                                RETURNING load_id;
                            """

SQL_UPDATE_SUCCESS_STATUS="""
                            UPDATE load_log
                            SET 
                                status = 'success'
                                , finished_at = NOW()
                                , amount_of_rows = (SELECT COUNT(*) FROM raw_pokemon WHERE load_id = %s)
                            WHERE load_id = %s;  
                        """



