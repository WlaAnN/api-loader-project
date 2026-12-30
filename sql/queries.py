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
                            FROM load_run
                            WHERE 
                                status = 'running' 
                                AND table_name = %s
                        """

SQL_STEP_FIND="""
                            SELECT
                                load_id
                                , status
                            FROM load_step
                            WHERE  
                                load_id = %s
                                AND step = %s;
                        """



SQL_LOADED_IDS_FIND="""
                        SELECT
                            pokemon_id
                        FROM raw_pokemon
                        WHERE load_id = %s
                    """

SQL_ABANDON_PROCESS="""
                    UPDATE load_run
                    SET 
                        status = 'abandoned'
                        , finished_at = NOW()
                    WHERE load_id = %s
                    """

SQL_ABANDON_ALL_STEPS="""
                    UPDATE load_step
                    SET 
                        status = 'abandoned'
                        , finished_at = NOW()
                    WHERE load_id = %s
                """

SQL_INSERT_NEW_LOAD_STEP="""
                            INSERT INTO load_step(
                                load_id
                                , step
                            )
                            VALUES
                                (%s, %s);
                        """

SQL_UPDATE_SUCCESS_STATUS="""
                            UPDATE load_step
                            SET 
                                status = 'success'
                                , finished_at = NOW()
                                , amount_of_rows = %s
                            WHERE load_id = %s AND step = %s;  
                        """

SQL_INSERT_STG_POKEMON="""
                    TRUNCATE TABLE stg_pokemon;
                    INSERT INTO stg_pokemon(
                        load_id
                        , pokemon_id
                        , name
                        , height
                        , weight
                        , species_name
                    )
                    SELECT
                        load_id
                        , pokemon_id
                        , NULLIF(TRIM(payload ->> 'name'), '')
                        , (payload ->> 'height')::INT
                        , (payload ->> 'weight')::INT
                        , NULLIF(TRIM(payload -> 'species' ->> 'name'), '')
                    FROM raw_pokemon
                    WHERE http_status = 200 AND load_id = %s;
                """

SQL_INSERT_STG_POKEMON_TYPE="""
                    TRUNCATE TABLE stg_pokemon_type;
                    INSERT INTO stg_pokemon_type(
                        load_id
                        , pokemon_id
                        , slot
                        , type_name
                    )	
                    SELECT
                        r.load_id
                        , r.pokemon_id
                        , (e.elem ->> 'slot')::INT AS slot
                        , NULLIF(TRIM(e.elem -> 'type' ->> 'name'), '') AS type_name
                    FROM raw_pokemon AS r
                    CROSS JOIN LATERAL jsonb_array_elements(r.payload -> 'types') AS e(elem)
                    WHERE r.http_status = 200 AND r.load_id = %s;
                """

##ПРОВЕРКИ STG
SQL_UNIQUE_ID_CHECK="""
                        SELECT
                            pokemon_id
                        FROM stg_pokemon
                        GROUP BY pokemon_id
                        HAVING COUNT(*) > 1
                    """

SQL_ID_IS_NOT_NULL_CHECK="""
                    SELECT
                        load_id
                    FROM stg_pokemon
                    WHERE pokemon_id IS NULL
                """

SQL_ID_TYPE_UNIQUE_CHECK="""
                            SELECT
                                pokemon_id
                                , type_name
                            FROM stg_pokemon_type
                            GROUP BY pokemon_id, type_name
                            HAVING COUNT(*) > 1
                        """

SQL_STG_AMOUNT="""  
                    SELECT
                        COUNT(*)
                    FROM stg_pokemon
                """

SQL_RAW_SUCCESS_AMOUNT="""
                            SELECT
                                COUNT(*)
                            FROM raw_pokemon
                            WHERE load_id = %s AND http_status = 200
                        """

SQL_LOAD_ID_CHECK="""
                    SELECT
                        load_id
                    FROM stg_pokemon
                    WHERE load_id != %s
                """

SQL_EVERY_POKEMON_TYPE_CHECK="""
                                SELECT
                                    *
                                FROM stg_pokemon p
                                LEFT JOIN stg_pokemon_type t
                                ON p.pokemon_id = t.pokemon_id
                                WHERE t.type_name IS NULL
                            """

SQL_TYPE_WITH_NO_POKEMON="""
                            SELECT
                                *
                            FROM stg_pokemon_type t
                            LEFT JOIN stg_pokemon p
                            ON p.pokemon_id = t.pokemon_id
                            WHERE p.pokemon_id IS NULL 
                        """



